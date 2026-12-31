// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Test} from "forge-std/Test.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";
import {FINToken} from "../src/FINToken.sol";
import {Faucet} from "../src/Faucet.sol";
import {IFaucet} from "../src/interfaces/IFaucet.sol";

contract RejectingToken is ERC20 {
    error TransferRejected();
    bool private immutable reverts;

    constructor(bool shouldRevert) ERC20("Rejecting Token", "REJECT") {
        reverts = shouldRevert;
        _mint(msg.sender, 1_000 ether);
    }

    function transfer(address, uint256) public view override returns (bool) {
        if (reverts) revert TransferRejected();
        return false;
    }

    function seed(address faucet) external {
        _transfer(msg.sender, faucet, 1_000 ether);
    }
}

contract TokenDistributionTest is Test {
    address private constant ALICE = address(0xA11CE);
    address private constant BOB = address(0xB0B);
    FINToken private token;
    Faucet private faucet;

    function setUp() public {
        vm.warp(0);
        token = new FINToken();
        faucet = new Faucet(token, address(this));
    }

    function testSupplyAndFaucetAllocation() public {
        assertEq(token.decimals(), 18);
        assertEq(token.symbol(), "FIN");
        assertEq(token.totalSupply(), 10_000_000 ether);
        assertEq(token.balanceOf(address(this)), 10_000_000 ether);
        token.transfer(address(faucet), 7_000_000 ether);
        assertEq(token.balanceOf(address(faucet)), 7_000_000 ether);
        assertEq(token.balanceOf(address(this)), 3_000_000 ether);
        assertEq(token.totalSupply(), 10_000_000 ether);
    }

    function testImmediateClaimAtTimeZeroAndExactCooldown() public {
        token.transfer(address(faucet), 2_000 ether);
        assertEq(faucet.nextClaimAt(ALICE), 0);
        assertEq(faucet.claimable(ALICE), 1_000 ether);
        vm.expectEmit(true, false, false, true, address(faucet));
        emit IFaucet.FaucetClaimed(ALICE, 1_000 ether, 1_000 ether, 1 days);
        vm.prank(ALICE);
        assertEq(faucet.claim(), 1_000 ether);
        assertEq(faucet.totalClaimed(ALICE), 1_000 ether);
        assertEq(token.balanceOf(ALICE), 1_000 ether);
        assertEq(faucet.nextClaimAt(ALICE), 1 days);
        vm.warp(1 days - 1);
        assertEq(faucet.claimable(ALICE), 0);
        vm.expectRevert(abi.encodeWithSelector(IFaucet.Cooldown.selector, 1 days));
        vm.prank(ALICE);
        faucet.claim();
        vm.warp(1 days);
        assertEq(faucet.claimable(ALICE), 1_000 ether);
        vm.prank(ALICE);
        faucet.claim();
        assertEq(faucet.nextClaimAt(ALICE), 2 days);
    }

    function testLifetimeCapIsPerWallet() public {
        token.transfer(address(faucet), 6_000 ether);
        for (uint256 index; index < 5; ++index) {
            vm.warp(index * 1 days);
            vm.prank(ALICE);
            faucet.claim();
        }
        vm.warp(5 days);
        assertEq(faucet.totalClaimed(ALICE), 5_000 ether);
        assertEq(faucet.claimable(ALICE), 0);
        vm.expectRevert(IFaucet.LifetimeLimit.selector);
        vm.prank(ALICE);
        faucet.claim();
        vm.prank(BOB);
        faucet.claim();
        assertEq(token.balanceOf(BOB), 1_000 ether);
    }

    function testDepletionDoesNotConsumeClaim() public {
        token.transfer(address(faucet), 1_000 ether);
        vm.prank(ALICE);
        faucet.claim();
        assertEq(faucet.claimable(BOB), 0);
        vm.expectRevert(IFaucet.Exhausted.selector);
        vm.prank(BOB);
        faucet.claim();
        assertEq(faucet.totalClaimed(BOB), 0);
        assertEq(faucet.nextClaimAt(BOB), 0);
        token.transfer(address(faucet), 1_000 ether);
        vm.prank(BOB);
        faucet.claim();
        assertEq(faucet.totalClaimed(BOB), 1_000 ether);
    }

    function testPauseRequiresAcceptedOwnershipAndDoesNotConsumeClaim() public {
        token.transfer(address(faucet), 1_000 ether);
        faucet.transferOwnership(ALICE);
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, ALICE));
        vm.prank(ALICE);
        faucet.pause();
        vm.prank(ALICE);
        faucet.acceptOwnership();
        vm.prank(ALICE);
        faucet.pause();
        assertTrue(faucet.paused());
        assertEq(faucet.claimable(BOB), 0);
        vm.expectRevert(Pausable.EnforcedPause.selector);
        vm.prank(BOB);
        faucet.claim();
        assertEq(faucet.totalClaimed(BOB), 0);
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, BOB));
        vm.prank(BOB);
        faucet.unpause();
        vm.prank(ALICE);
        faucet.unpause();
        vm.prank(BOB);
        faucet.claim();
        assertEq(token.balanceOf(BOB), 1_000 ether);
    }

    function testInvalidToken() public {
        vm.expectRevert(IFaucet.InvalidToken.selector);
        new Faucet(ERC20(address(0)), address(this));
    }

    function testFalseTransferRollsBackClaim() public {
        assertTransferFailureRollsBackClaim(false);
    }

    function testRevertingTransferRollsBackClaim() public {
        assertTransferFailureRollsBackClaim(true);
    }

    function assertTransferFailureRollsBackClaim(bool shouldRevert) private {
        RejectingToken rejecting = new RejectingToken(shouldRevert);
        Faucet failingFaucet = new Faucet(rejecting, address(this));
        rejecting.seed(address(failingFaucet));

        if (shouldRevert) {
            vm.expectRevert(RejectingToken.TransferRejected.selector);
        } else {
            vm.expectRevert(abi.encodeWithSelector(SafeERC20.SafeERC20FailedOperation.selector, address(rejecting)));
        }
        vm.prank(ALICE);
        failingFaucet.claim();
        assertEq(failingFaucet.totalClaimed(ALICE), 0);
        assertEq(failingFaucet.nextClaimAt(ALICE), 0);
        assertEq(rejecting.balanceOf(ALICE), 0);
        assertEq(rejecting.balanceOf(address(failingFaucet)), 1_000 ether);
    }
}
