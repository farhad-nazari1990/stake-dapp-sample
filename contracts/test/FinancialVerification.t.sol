// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {PoolSetup} from "./StakingPool.t.sol";
import {StakingPool} from "../src/StakingPool.sol";
import {Faucet} from "../src/Faucet.sol";
import {IStakingPool} from "../src/interfaces/IStakingPool.sol";
import {IFaucet} from "../src/interfaces/IFaucet.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

abstract contract FundedPools is PoolSetup {
    function setUp() public virtual override {
        super.setUp();
        registry.freeze();
        flexible.fundBudgets(300_000 ether, 40_000 ether);
        locked.fundBudgets(500_000 ether, 60_000 ether);
        flexible.activate();
        locked.activate();
    }
}

contract FinancialVerificationTest is FundedPools {
    function testGoldenVectors() public {
        string memory json = vm.readFile("../shared/fixtures/accounting-v1.json");
        fundWallet(ALICE);
        vm.startPrank(ALICE);
        flexible.stake(10 ether, address(0));
        flexible.withdraw(1, 10 ether);
        vm.stopPrank();
        for (uint256 i; i < 8; ++i) {
            uint256 checkpoint = vm.snapshotState();
            checkCase(json, string.concat(".cases[", vm.toString(i), "]"));
            assertTrue(vm.revertToStateAndDelete(checkpoint));
        }
        assertFalse(vm.keyExistsJson(json, ".cases[8]"));
    }

    function raw(string memory json, string memory path, string memory field) private pure returns (uint256) {
        return vm.parseUint(vm.parseJsonString(json, string.concat(path, field)));
    }

    function checkCase(string memory json, string memory path) private {
        StakingPool pool = vm.parseJsonUint(json, string.concat(path, ".aprBps")) == 500 ? flexible : locked;
        uint256 principal = raw(json, path, ".segments[0].principalRaw");
        uint256 id = pool.stake(principal, ALICE);
        uint256 timestamp = START;
        for (uint256 i;; ++i) {
            string memory segment = string.concat(path, ".segments[", vm.toString(i), "]");
            if (!vm.keyExistsJson(json, segment)) break;
            uint256 next = raw(json, segment, ".principalRaw");
            if (next != principal) pool.withdraw(id, principal - next);
            principal = next;
            timestamp += vm.parseJsonUint(json, string.concat(segment, ".seconds"));
            vm.warp(timestamp);
            uint256 expected = raw(json, segment, ".newRaw");
            assertEq(pool.earned(id), expected);
            if (expected == 0) {
                vm.expectRevert(IStakingPool.ZeroReward.selector);
                pool.claim(id);
            } else {
                assertEq(pool.claim(id), expected);
            }
            assertEq(pool.getPosition(id).rewardRemainder, raw(json, segment, ".carry"));
        }
        assertEq(pool.getBudgetState().stakingPaid, raw(json, path, ".totalRaw"));
        assertEq(pool.claimableReferralRewards(ALICE), raw(json, path, ".referralRaw"));
    }

    function testFuzz_WeightedPrincipal(uint128 size, uint128 reduction, uint32 split, uint32 finish, bool useLock)
        public
    {
        StakingPool pool = useLock ? locked : flexible;
        uint256 initial = bound(size, 20 ether, 5_000_000 ether);
        uint256 removed = bound(reduction, 1, initial - 10 ether);
        uint256 first = bound(split, 300, 365 days);
        uint256 last = bound(finish, first, 400 days);
        uint256 id = pool.stake(initial, address(0));
        vm.warp(START + first);
        uint256 paid = pool.claim(id);
        pool.withdraw(id, removed);
        vm.warp(START + last);
        uint256 duration = last > 365 days ? 365 days : last;
        uint256 weighted = removed * first + (initial - removed) * duration;
        uint256 numerator = weighted * (useLock ? 800 : 500);
        assertEq(paid + pool.earned(id), numerator / 315360000000);
        if (duration > first) paid += pool.claim(id);
        assertEq(paid, numerator / 315360000000);
        assertEq(pool.getPosition(id).rewardRemainder, numerator % 315360000000);
        pool.withdraw(id, initial - removed);
        assertEq(pool.getPosition(id).rewardRemainder, 0);
        assertEq(pool.totalStaked(), 0);
    }

    function testFuzz_Cooldown(uint32 delta) public {
        Faucet faucet = new Faucet(token, address(this));
        token.transfer(address(faucet), 2000 ether);
        faucet.claim();
        uint256 elapsed = bound(delta, 0, 2 days);
        vm.warp(START + elapsed);
        if (elapsed < 1 days) {
            vm.expectRevert(abi.encodeWithSelector(IFaucet.Cooldown.selector, uint256(START) + 1 days));
            faucet.claim();
            assertEq(faucet.totalClaimed(address(this)), 1000 ether);
        } else {
            assertEq(faucet.claim(), 1000 ether);
            assertEq(faucet.nextClaimAt(address(this)), START + elapsed + 1 days);
        }
    }

    function testPausedFaucetCannotLoseItsOnlyRecoveryPath() public {
        Faucet faucet = new Faucet(token, address(this));
        token.transfer(address(faucet), 1000 ether);
        faucet.pause();
        vm.expectRevert(Pausable.EnforcedPause.selector);
        faucet.renounceOwnership();
        faucet.unpause();
        faucet.renounceOwnership();
        assertEq(faucet.claim(), 1000 ether);
    }

    function testDistributionAndDonationsDoNotChangeBudgets() public {
        Faucet faucet = new Faucet(token, address(this));
        token.transfer(address(faucet), 7_000_000 ether);
        assertEq(token.balanceOf(address(this)), 2_100_000 ether);
        token.transfer(address(locked), 1 ether);
        assertEq(locked.getBudgetState().stakingFunded, 500_000 ether);
        assertEq(locked.getBudgetState().referralFunded, 60_000 ether);
        assertEq(locked.totalStaked(), 0);
        assertEq(flexible.getBudgetState().referralFunded, 40_000 ether);
        assertEq(token.totalSupply(), 10_000_000 ether);
    }

    function testReferralPaymentRollbackAndNoRecursiveCredit() public {
        flexible.stake(10 ether, address(0));
        fundWallet(ALICE);
        fundWallet(BOB);
        vm.prank(ALICE);
        locked.stake(10 ether, address(this));
        vm.prank(BOB);
        flexible.stake(100 ether, ALICE);
        vm.warp(START + 1 days);
        vm.prank(BOB);
        flexible.claim(2);
        uint256 credit = 1369863013698630;
        assertEq(flexible.claimableReferralRewards(ALICE), credit);
        assertEq(locked.claimableReferralRewards(ALICE), 0);
        vm.prank(BOB);
        vm.expectRevert(IStakingPool.ZeroReward.selector);
        flexible.claimReferralRewards();
        vm.mockCall(address(token), abi.encodeCall(IERC20.transfer, (ALICE, credit)), abi.encode(false));
        vm.expectRevert(abi.encodeWithSelector(SafeERC20.SafeERC20FailedOperation.selector, address(token)));
        vm.prank(ALICE);
        flexible.claimReferralRewards();
        vm.clearMockedCalls();
        assertEq(flexible.getBudgetState().referralPaid, 0);
        assertEq(flexible.getBudgetState().referralOutstanding, credit);
        flexible.pauseDeposits();
        vm.prank(ALICE);
        assertEq(flexible.claimReferralRewards(), credit);
        assertEq(flexible.claimableReferralRewards(address(this)), 0);
        assertEq(flexible.getBudgetState().stakingPaid, 13698630136986301);
        assertEq(locked.getBudgetState().referralPaid, 0);
    }

    function testHistoryBoundedAcrossRepeatedClosures() public {
        for (uint256 i; i < 101; ++i) {
            uint256 id = flexible.stake(10 ether, address(0));
            flexible.withdraw(id, 10 ether);
        }
        assertEq(flexible.positionIds(address(this), 0, 100).length, 100);
        assertEq(flexible.positionIds(address(this), 100, 100)[0], 101);
        assertEq(flexible.activePositionIds(address(this)).length, 0);
        vm.expectRevert(IStakingPool.InvalidPageLimit.selector);
        flexible.positionIds(address(this), 0, 0);
    }

    function testPauseTransitionsAndOwnershipHandoff() public {
        vm.expectRevert(StakingPool.DepositsNotPaused.selector);
        flexible.unpauseDeposits();
        flexible.pauseDeposits();
        vm.expectRevert(IStakingPool.DepositsPaused.selector);
        flexible.pauseDeposits();
        vm.expectRevert(IStakingPool.DepositsPaused.selector);
        flexible.renounceOwnership();
        flexible.transferOwnership(ALICE);
        vm.startPrank(ALICE);
        flexible.acceptOwnership();
        vm.expectEmit(false, false, false, true, address(flexible));
        emit IStakingPool.DepositsPauseChanged(false);
        flexible.unpauseDeposits();
        flexible.renounceOwnership();
        vm.stopPrank();
        assertEq(flexible.owner(), address(0));
        assertEq(flexible.stake(10 ether, address(0)), 1);
    }

    function testCompoundRequiresANewPosition() public {
        flexible.stake(1000 ether, address(0));
        vm.warp(START + 180 days);
        uint256 reward = flexible.claim(1);
        assertEq(flexible.getPosition(1).principal, 1000 ether);
        uint256 id = flexible.stake(reward, address(0));
        assertEq(id, 2);
        assertEq(flexible.earned(id), 0);
        assertEq(flexible.totalStaked(), 1000 ether + reward);
        vm.warp(END);
        assertEq(flexible.claim(1) + reward, 50 ether);
        assertEq(flexible.claim(id), reward * 185 / (365 * 20));
    }
}
