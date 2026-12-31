// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Test} from "forge-std/Test.sol";
import {FundedPools} from "./FinancialVerification.t.sol";
import {FINToken} from "../src/FINToken.sol";
import {StakingPool} from "../src/StakingPool.sol";
import {Position, BudgetState} from "../src/interfaces/FINTypes.sol";

contract AccountingHandler is Test {
    struct Slice {
        address user;
        uint256 opened;
        uint256 principal;
        uint256 exitedSeconds;
        uint256 claimed;
        uint256 settled;
    }

    struct Ledger {
        Slice[] slices;
        uint256 paid;
        uint256 referred;
        uint256 pulled;
        uint256 donations;
        mapping(address => uint256) count;
        mapping(address => uint256) deposits;
    }

    uint256 private constant END = 100 + 365 days;
    address private constant REF = address(0x101);
    FINToken private immutable token;
    StakingPool[2] private pools;
    Ledger[2] private books;
    mapping(address => uint256) private wallets;

    constructor(FINToken fin, StakingPool flexible, StakingPool locked) {
        token = fin;
        pools = [flexible, locked];
        for (uint256 i; i < 3; ++i) {
            address user = actor(i);
            wallets[user] = 100_000 ether;
            vm.startPrank(user);
            fin.approve(address(flexible), type(uint256).max);
            fin.approve(address(locked), type(uint256).max);
            vm.stopPrank();
        }
    }

    function actor(uint256 index) private pure returns (address) {
        return address(uint160(0x101 + index % 3));
    }

    function advance(uint32 elapsed) external {
        vm.warp(block.timestamp + bound(elapsed, 1, 90 days));
    }

    function deposit(bool locked, uint8 who, uint96 size) public {
        uint256 index = locked ? 1 : 0;
        Ledger storage book = books[index];
        address user = actor(who);
        if (block.timestamp >= END || (locked && block.timestamp + 300 > END) || book.count[user] == 10) return;
        uint256 amount = bound(size, 10 ether, 4_000 ether);
        book.slices.push(Slice(user, block.timestamp, amount, 0, 0, block.timestamp));
        book.count[user]++;
        book.deposits[user] += amount;
        wallets[user] -= amount;
        vm.prank(user);
        uint256 id = pools[index].stake(amount, user == REF ? address(0) : REF);
        assertEq(id, book.slices.length);
    }

    function withdraw(bool locked, uint256 seed, uint96 size, bool close) external {
        uint256 index = locked ? 1 : 0;
        Ledger storage book = books[index];
        if (book.slices.length == 0) return;
        uint256 slot = seed % book.slices.length;
        Slice storage s = book.slices[slot];
        if (s.principal == 0 || (locked && block.timestamp < s.opened + 300)) return;
        uint256 amount = close || s.principal == 10 ether ? s.principal : bound(size, 1, s.principal - 10 ether);
        s.settled = through();
        s.exitedSeconds += amount * (s.settled - s.opened);
        s.principal -= amount;
        if (s.principal == 0) book.count[s.user]--;
        book.deposits[s.user] -= amount;
        wallets[s.user] += amount;
        vm.prank(s.user);
        pools[index].withdraw(slot + 1, amount);
    }

    function through() private view returns (uint256) {
        return block.timestamp > END ? END : block.timestamp;
    }

    // Integrate each withdrawn slice from opening to exit, then round the lifetime sum once.
    function numerator(Slice storage s, uint256 at, uint256 index) private view returns (uint256) {
        return (s.exitedSeconds + s.principal * (at - s.opened)) * (index == 0 ? 500 : 800);
    }

    function claim(bool locked, uint256 seed) external {
        uint256 index = locked ? 1 : 0;
        Ledger storage book = books[index];
        if (book.slices.length == 0) return;
        uint256 slot = seed % book.slices.length;
        Slice storage s = book.slices[slot];
        uint256 reward = numerator(s, through(), index) / 315360000000 - s.claimed;
        if (reward == 0) return;
        if (s.principal != 0) s.settled = through();
        s.claimed += reward;
        book.paid += reward;
        if (s.user != REF) book.referred += reward;
        wallets[s.user] += reward;
        vm.prank(s.user);
        assertEq(pools[index].claim(slot + 1), reward);
    }

    function pull(bool locked) external {
        uint256 index = locked ? 1 : 0;
        Ledger storage book = books[index];
        uint256 credit = book.referred / 10 - book.pulled;
        if (credit == 0) return;
        book.pulled += credit;
        wallets[REF] += credit;
        vm.prank(REF);
        assertEq(pools[index].claimReferralRewards(), credit);
    }

    function donate(bool locked, uint64 amount) external {
        uint256 index = locked ? 1 : 0;
        books[index].donations += amount;
        wallets[REF] -= amount;
        vm.prank(REF);
        assertTrue(token.transfer(address(pools[index]), amount));
    }

    function verify(uint256 index) external view {
        Ledger storage book = books[index];
        StakingPool pool = pools[index];
        uint256 principal;
        uint256 unpaid;
        for (uint256 i; i < book.slices.length; ++i) {
            Slice storage s = book.slices[i];
            Position memory p = pool.getPosition(i + 1);
            assertEq(p.owner, s.user);
            assertEq(p.openedAt, s.opened);
            assertEq(p.unlockAt, s.opened + (index == 0 ? 0 : 300));
            assertEq(p.lastAccrualTime, s.settled);
            assertEq(p.principal, s.principal);
            assertEq(p.closed, s.principal == 0);
            uint256 settled = numerator(s, s.settled, index);
            assertEq(p.rewardRemainder, p.closed ? 0 : settled % 315360000000);
            assertEq(p.accruedRewards + s.claimed, settled / 315360000000);
            uint256 due = numerator(s, through(), index) / 315360000000 - s.claimed;
            assertEq(pool.earned(i + 1), due);
            unpaid += due;
            principal += s.principal;
        }
        for (uint256 i; i < 3; ++i) {
            address user = actor(i);
            assertEq(token.balanceOf(user), wallets[user]);
            assertEq(pool.totalStakedBy(user), book.deposits[user]);
            assertEq(pool.activePositionCount(user), book.count[user]);
            assertLe(book.count[user], 10);
            assertEq(pool.claimableReferralRewards(user), user == REF ? book.referred / 10 - book.pulled : 0);
        }
        assertEq(pool.totalStaked(), principal);
        assertLe(principal, 5_000_000 ether);
        BudgetState memory b = pool.getBudgetState();
        assertEq(b.stakingFunded, index == 0 ? 300_000 ether : 500_000 ether);
        assertEq(b.referralFunded, index == 0 ? 40_000 ether : 60_000 ether);
        assertEq(b.stakingPaid, book.paid);
        assertEq(b.referralPaid, book.pulled);
        assertEq(b.referralOutstanding + book.pulled, book.referred / 10);
        assertLe(book.paid + unpaid, b.stakingFunded);
        assertLe(book.referred / 10, b.referralFunded);
        assertEq(
            token.balanceOf(address(pool)),
            principal + b.stakingFunded + b.referralFunded + book.donations - book.paid - book.pulled
        );
    }
}

contract AccountingInvariantTest is FundedPools {
    AccountingHandler private handler;

    function setUp() public override {
        super.setUp();
        handler = new AccountingHandler(token, flexible, locked);
        for (uint160 i; i < 3; ++i) {
            token.transfer(address(0x101 + i), 100_000 ether);
        }
        handler.deposit(false, 0, 10 ether);
        handler.deposit(true, 1, 100 ether);
        handler.deposit(false, 2, 100 ether);
        targetContract(address(handler));
    }

    function testDeterministicHandlerReplay() public {
        handler.advance(1 days);
        handler.withdraw(false, 1, 25 ether, false);
        handler.claim(false, 1);
        handler.pull(false);
        handler.donate(true, 1 ether);
        handler.verify(0);
        handler.verify(1);
        handler.advance(90 days);
        handler.withdraw(true, 0, 0, true);
        handler.claim(true, 0);
        handler.pull(true);
        handler.verify(0);
        handler.verify(1);
    }

    function invariant_Accounting() public view {
        handler.verify(0);
        handler.verify(1);
        assertEq(token.totalSupply(), 10_000_000 ether);
        assertEq(registry.referrerOf(address(0x102)), address(0x101));
        assertEq(registry.referrerOf(address(0x103)), address(0x101));
    }
}
