// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Test} from "forge-std/Test.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {IERC20Errors} from "@openzeppelin/contracts/interfaces/draft-IERC6093.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {FINToken} from "../src/FINToken.sol";
import {ReferralRegistry} from "../src/ReferralRegistry.sol";
import {StakingPool} from "../src/StakingPool.sol";
import {IStakingPool} from "../src/interfaces/IStakingPool.sol";
import {IReferralRegistry} from "../src/interfaces/IReferralRegistry.sol";
import {Position, PoolConfig, BudgetState} from "../src/interfaces/FINTypes.sol";

contract CallbackToken is FINToken {
    function transferFrom(address from, address to, uint256 amount) public override(ERC20, IERC20) returns (bool) {
        super.transferFrom(from, to, amount);
        IStakingPool(to).claimReferralRewards();
        return true;
    }
}

abstract contract PoolSetup is Test {
    address internal constant ALICE = address(0xA11CE);
    address internal constant BOB = address(0xB0B);
    uint64 internal constant START = 100;
    uint64 internal constant END = START + 365 days;
    FINToken internal token;
    ReferralRegistry internal registry;
    StakingPool internal flexible;
    StakingPool internal locked;

    function setUp() public virtual {
        vm.warp(START);
        token = new FINToken();
        registry = new ReferralRegistry(address(token), address(this));
        flexible = new StakingPool(token, registry, false, address(this));
        locked = new StakingPool(token, registry, true, address(this));
        registry.authorizePool(address(flexible));
        registry.authorizePool(address(locked));
        token.approve(address(flexible), type(uint256).max);
        token.approve(address(locked), type(uint256).max);
    }

    function fundWallet(address user) internal {
        token.transfer(user, 1_000 ether);
        vm.startPrank(user);
        token.approve(address(flexible), type(uint256).max);
        token.approve(address(locked), type(uint256).max);
        vm.stopPrank();
    }
}

contract PoolAdminTest is PoolSetup {
    function testReentrantFundingTransferRollsBack() public {
        CallbackToken callback = new CallbackToken();
        StakingPool pool = new StakingPool(callback, registry, false, address(this));
        callback.approve(address(pool), 10 ether);
        vm.expectRevert(ReentrancyGuard.ReentrancyGuardReentrantCall.selector);
        pool.fundBudgets(10 ether, 0);
        assertEq(callback.balanceOf(address(pool)), 0);
        assertEq(pool.getBudgetState().stakingFunded, 0);
    }

    function testSetupAndExactFunding() public {
        vm.expectRevert(IStakingPool.PoolInactive.selector);
        flexible.stake(10 ether, address(0));
        vm.expectRevert(IStakingPool.PoolInactive.selector);
        flexible.renounceOwnership();
        vm.expectRevert(IReferralRegistry.RegistryNotFrozen.selector);
        flexible.activate();
        registry.freeze();
        StakingPool outsider = new StakingPool(token, registry, false, address(this));
        vm.expectRevert(IReferralRegistry.UnauthorizedPool.selector);
        outsider.activate();

        token.transfer(address(flexible), 340_000 ether);
        vm.expectRevert(IStakingPool.InvalidBudgets.selector);
        flexible.activate();
        vm.expectRevert(IStakingPool.InvalidAmount.selector);
        flexible.fundBudgets(0, 0);
        vm.expectRevert(IStakingPool.InvalidBudgets.selector);
        flexible.fundBudgets(300_000 ether + 1, 0);
        vm.expectRevert(IStakingPool.InvalidBudgets.selector);
        flexible.fundBudgets(0, 40_000 ether + 1);
        vm.expectEmit(true, false, false, true, address(flexible));
        emit IStakingPool.BudgetsFunded(address(this), 300_000 ether, 0);
        flexible.fundBudgets(300_000 ether, 0);
        vm.expectRevert(IStakingPool.InvalidBudgets.selector);
        flexible.activate();
        flexible.fundBudgets(0, 40_000 ether);
        vm.expectEmit(false, false, false, true, address(flexible));
        emit IStakingPool.PoolActivated(START, END, 500);
        flexible.activate();
        PoolConfig memory config = flexible.getPoolConfig();
        assertTrue(config.activated);
        assertEq(config.rewardStart, START);
        assertEq(config.rewardEnd, END);
        assertEq(config.referralBps, 1000);
        assertEq(config.minStake, 10 ether);
        assertEq(config.maxActivePositions, 10);
        assertEq(config.capacity, 5_000_000 ether);
        vm.expectRevert(IStakingPool.AlreadyActivated.selector);
        flexible.activate();
        vm.expectRevert(IStakingPool.AlreadyActivated.selector);
        flexible.fundBudgets(1, 0);
    }

    function testAdminAccessAndFundingRollback() public {
        bytes memory denied = abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, ALICE);
        vm.startPrank(ALICE);
        vm.expectRevert(denied);
        flexible.activate();
        vm.expectRevert(denied);
        flexible.fundBudgets(1, 0);
        vm.expectRevert(denied);
        flexible.pauseDeposits();
        vm.expectRevert(denied);
        flexible.unpauseDeposits();
        vm.stopPrank();
        token.approve(address(flexible), 0);
        vm.expectRevert(
            abi.encodeWithSelector(IERC20Errors.ERC20InsufficientAllowance.selector, address(flexible), 0, 3)
        );
        flexible.fundBudgets(1, 2);
        assertEq(flexible.getBudgetState().stakingFunded, 0);
        assertEq(flexible.getBudgetState().referralFunded, 0);
    }
}

contract StakingPoolTest is PoolSetup {
    function setUp() public override {
        super.setUp();
        registry.freeze();
        flexible.fundBudgets(300_000 ether, 40_000 ether);
        locked.fundBudgets(500_000 ether, 60_000 ether);
        flexible.activate();
        locked.activate();
    }

    function assertSolvent(StakingPool pool) private view {
        BudgetState memory b = pool.getBudgetState();
        assertLe(b.referralPaid + b.referralOutstanding, b.referralFunded);
        assertEq(
            token.balanceOf(address(pool)),
            pool.totalStaked() + b.stakingFunded - b.stakingPaid + b.referralFunded - b.referralPaid
        );
    }

    function testPartialWithdrawalSettlesOldPrincipalAndClosePreservesReward() public {
        uint256 id = flexible.stake(1000 ether, address(0));
        uint256 other = flexible.stake(100 ether, address(0));
        assertEq(id, 1);
        assertEq(other, 2);
        vm.warp(START + 30 days);
        assertEq(flexible.earned(id), 4109589041095890410);
        assertEq(flexible.getPosition(id).lastAccrualTime, START);
        flexible.withdraw(id, 400 ether);
        Position memory p = flexible.getPosition(id);
        assertEq(p.rewardRemainder, 302400000000);
        assertEq(p.accruedRewards, 4109589041095890410);
        assertEq(p.principal, 600 ether);
        assertEq(flexible.totalStakedBy(address(this)), 700 ether);
        assertEq(flexible.earned(other), 410958904109589041);
        vm.warp(START + 60 days);
        uint256 expected = 6575342465753424657;
        vm.expectEmit(true, true, false, true, address(flexible));
        emit IStakingPool.Withdrawn(address(this), id, 600 ether, 0);
        vm.expectEmit(true, true, false, true, address(flexible));
        emit IStakingPool.PositionClosed(address(this), id, expected);
        flexible.withdraw(id, 600 ether);
        p = flexible.getPosition(id);
        assertTrue(p.closed);
        assertEq(p.rewardRemainder, 0);
        assertEq(flexible.activePositionIds(address(this))[0], other);
        assertEq(flexible.totalStaked(), 100 ether);
        assertEq(flexible.getBudgetState().stakingPaid, 0);
        vm.warp(END + 1);
        assertEq(flexible.earned(id), expected);
        assertEq(flexible.claim(id), expected);
        assertEq(flexible.earned(id), 0);
        assertEq(flexible.getBudgetState().referralOutstanding, 0);
        vm.expectRevert(IStakingPool.ZeroReward.selector);
        flexible.claim(id);
        vm.expectRevert(IStakingPool.InsufficientPrincipal.selector);
        flexible.withdraw(id, 1);
        assertSolvent(flexible);
    }

    function testLockedClaimUnlockAndPause() public {
        uint256 id = locked.stake(1000 ether, address(0));
        vm.expectRevert(IStakingPool.ZeroReward.selector);
        locked.claim(id);
        vm.warp(START + 1);
        assertEq(locked.claim(id), 2536783358701);
        vm.warp(START + 299);
        assertEq(locked.withdrawable(id), 0);
        vm.expectRevert(abi.encodeWithSelector(IStakingPool.PositionLocked.selector, START + 300));
        locked.withdraw(id, 10 ether);
        vm.expectEmit(false, false, false, true, address(locked));
        emit IStakingPool.DepositsPauseChanged(true);
        locked.pauseDeposits();
        vm.expectRevert(IStakingPool.DepositsPaused.selector);
        locked.stake(10 ether, address(0));
        vm.warp(START + 300);
        assertEq(locked.withdrawable(id), 1000 ether);
        assertEq(locked.claim(id), 758498224251649);
        assertEq(locked.getPosition(id).rewardRemainder, 24000000000);
        locked.withdraw(id, 990 ether);
        assertEq(locked.getPosition(id).unlockAt, START + 300);
        vm.warp(START + 301);
        assertGt(locked.earned(id), 0);
        locked.withdraw(id, 10 ether);
        assertGt(locked.claim(id), 0);
        locked.unpauseDeposits();
        assertEq(locked.stake(10 ether, address(0)), 2);
        assertSolvent(locked);
    }

    function testFinalDepositBoundariesAndExpiredExits() public {
        vm.warp(END - 300);
        locked.stake(1000 ether, address(0));
        vm.warp(END - 299);
        vm.expectRevert(IStakingPool.LockBeyondEnd.selector);
        locked.stake(10 ether, address(0));
        vm.warp(END - 1);
        flexible.stake(100 ether, address(0));
        vm.warp(END);
        vm.expectRevert(IStakingPool.RewardPeriodEnded.selector);
        flexible.stake(10 ether, address(0));
        uint256 reward = flexible.earned(1);
        vm.warp(END + 365 days);
        assertEq(flexible.claim(1), reward);
        locked.withdraw(1, 1000 ether);
        assertEq(locked.claim(1), 761035007610350);
        assertEq(locked.getPosition(1).lastAccrualTime, END);
        assertSolvent(locked);
    }

    function testMinimumOwnershipAndHistory() public {
        vm.expectRevert(IStakingPool.UnknownPosition.selector);
        flexible.getPosition(0);
        vm.expectRevert(IStakingPool.InvalidAmount.selector);
        flexible.stake(0, address(0));
        vm.expectRevert(IStakingPool.BelowMinimum.selector);
        flexible.stake(10 ether - 1, address(0));
        for (uint256 i; i < 10; ++i) {
            flexible.stake(10 ether, address(0));
        }
        vm.expectRevert(IStakingPool.TooManyPositions.selector);
        flexible.stake(10 ether, address(0));
        vm.expectRevert(IStakingPool.DustPrincipal.selector);
        flexible.withdraw(1, 1);
        vm.expectRevert(IStakingPool.InvalidAmount.selector);
        flexible.withdraw(1, 0);
        vm.expectRevert(IStakingPool.InsufficientPrincipal.selector);
        flexible.withdraw(1, 10 ether + 1);
        vm.startPrank(ALICE);
        vm.expectRevert(IStakingPool.NotPositionOwner.selector);
        flexible.withdraw(1, 10 ether);
        vm.expectRevert(IStakingPool.NotPositionOwner.selector);
        flexible.claim(1);
        vm.stopPrank();
        flexible.withdraw(1, 10 ether);
        assertEq(flexible.stake(10 ether, address(0)), 11);
        assertEq(flexible.activePositionCount(address(this)), 10);
        assertEq(flexible.positionIds(address(this), 0, 100)[0], 1);
        assertEq(flexible.positionIds(address(this), 10, 2)[0], 11);
        assertEq(flexible.positionIds(address(this), type(uint256).max, 100).length, 0);
        vm.expectRevert(IStakingPool.InvalidPageLimit.selector);
        flexible.positionIds(address(this), 0, 101);
    }

    function testCapacityAndMaximumAnnualLiabilities() public {
        fundWallet(ALICE);
        vm.prank(ALICE);
        flexible.stake(10 ether, address(0));
        vm.prank(ALICE);
        flexible.withdraw(1, 10 ether);
        locked.stake(5_000_000 ether, ALICE);
        vm.expectRevert(IStakingPool.CapacityExceeded.selector);
        locked.stake(10 ether, address(0));
        vm.warp(END);
        assertEq(locked.claim(1), 400_000 ether);
        assertEq(locked.claimableReferralRewards(ALICE), 40_000 ether);
        locked.withdraw(1, 5_000_000 ether);
        vm.prank(ALICE);
        assertEq(locked.claimReferralRewards(), 40_000 ether);
        assertSolvent(locked);
    }

    function testCrossPoolBindingEventsAndDailyCarry() public {
        flexible.stake(10 ether, address(0));
        fundWallet(ALICE);
        vm.expectEmit(true, true, false, true, address(registry));
        emit IReferralRegistry.FirstStakeRegistered(ALICE, address(this));
        vm.expectEmit(true, true, false, true, address(flexible));
        emit IStakingPool.Staked(ALICE, 2, 100 ether, START);
        vm.startPrank(ALICE);
        flexible.stake(100 ether, address(this));
        locked.stake(100 ether, address(0));
        vm.expectRevert(IReferralRegistry.ReferrerChanged.selector);
        locked.stake(100 ether, BOB);
        vm.warp(START + 1 days);
        vm.expectEmit(true, true, false, true, address(flexible));
        emit IStakingPool.RewardClaimed(ALICE, 2, 13698630136986301);
        vm.expectEmit(true, true, true, true, address(flexible));
        emit IStakingPool.ReferralRewardAccrued(address(this), ALICE, 2, 1369863013698630);
        uint256 paid = flexible.claim(2);
        assertEq(flexible.getPosition(2).rewardRemainder, 116640000000);
        for (uint256 day = 2; day <= 30; ++day) {
            vm.warp(START + day * 1 days);
            paid += flexible.claim(2);
        }
        assertEq(paid, 410958904109589041);
        assertEq(flexible.getPosition(2).rewardRemainder, 30240000000);
        uint256 lockedPaid = locked.claim(1);
        vm.stopPrank();
        assertEq(locked.claimableReferralRewards(address(this)), lockedPaid / 10);
        uint256 credit = 41095890410958904;
        assertEq(flexible.getBudgetState().referralOutstanding, credit);
        vm.expectEmit(true, false, false, true, address(flexible));
        emit IStakingPool.ReferralRewardClaimed(address(this), credit);
        assertEq(flexible.claimReferralRewards(), credit);
        assertEq(flexible.getBudgetState().referralOutstanding, 0);
        assertEq(flexible.getBudgetState().referralPaid, credit);
        vm.expectRevert(IStakingPool.ZeroReward.selector);
        flexible.claimReferralRewards();
        assertSolvent(flexible);
        assertSolvent(locked);
    }

    function testReferralCarrySharedAcrossUsersSurvivesPull() public {
        flexible.stake(10 ether, address(0));
        fundWallet(ALICE);
        fundWallet(BOB);
        vm.prank(ALICE);
        flexible.stake(100 ether, address(this));
        vm.prank(BOB);
        flexible.stake(100 ether, address(this));
        vm.warp(START + 1);
        vm.prank(ALICE);
        uint256 first = flexible.claim(2);
        uint256 pulled = flexible.claimReferralRewards();
        vm.prank(BOB);
        uint256 second = flexible.claim(3);
        assertEq(first, 158548959918);
        assertEq(second, first);
        assertEq(flexible.claimableReferralRewards(address(this)), second / 10 + 1);
        assertEq(pulled + flexible.claimReferralRewards(), (first + second) / 10);
        assertSolvent(flexible);
    }

    function testFlexibleFullYearAtCapacity() public {
        flexible.stake(5_000_000 ether, address(0));
        vm.warp(END);
        assertEq(flexible.claim(1), 250_000 ether);
        assertEq(flexible.getBudgetState().referralOutstanding, 0);
        flexible.withdraw(1, 5_000_000 ether);
        assertSolvent(flexible);
    }

    function testTransferFailuresRevertRegistryHistoryAndPayments() public {
        vm.expectRevert(
            abi.encodeWithSelector(IERC20Errors.ERC20InsufficientAllowance.selector, address(flexible), 0, 10 ether)
        );
        vm.prank(ALICE);
        flexible.stake(10 ether, address(0));
        assertFalse(registry.hasStaked(ALICE));
        assertEq(flexible.positionIds(ALICE, 0, 100).length, 0);
        assertEq(flexible.totalStaked(), 0);

        assertEq(flexible.stake(100 ether, address(0)), 1);
        vm.warp(START + 1 days);
        vm.mockCall(address(token), abi.encodeWithSelector(IERC20.transfer.selector), abi.encode(false));
        bytes memory failure = abi.encodeWithSelector(SafeERC20.SafeERC20FailedOperation.selector, address(token));
        vm.expectRevert(failure);
        flexible.claim(1);
        assertEq(flexible.getBudgetState().stakingPaid, 0);
        assertEq(flexible.getPosition(1).lastAccrualTime, START);
        vm.expectRevert(failure);
        flexible.withdraw(1, 100 ether);
        assertEq(flexible.activePositionCount(address(this)), 1);
        assertEq(flexible.totalStaked(), 100 ether);
        vm.clearMockedCalls();
        flexible.withdraw(1, 100 ether);
        assertSolvent(flexible);
    }
}
