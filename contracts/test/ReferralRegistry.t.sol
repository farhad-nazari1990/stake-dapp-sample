// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Test} from "forge-std/Test.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {FINToken} from "../src/FINToken.sol";
import {ReferralRegistry} from "../src/ReferralRegistry.sol";
import {IReferralRegistry} from "../src/interfaces/IReferralRegistry.sol";
import {PoolConfig} from "../src/interfaces/FINTypes.sol";

contract RegistryPoolFixture {
    error StakeFailed();

    PoolConfig private config;

    constructor(address token, address registry, uint256 apr, uint64 lockDuration) {
        config.token = token;
        config.referralRegistry = registry;
        config.aprBps = apr;
        config.lockDuration = lockDuration;
    }

    function getPoolConfig() external view returns (PoolConfig memory) {
        return config;
    }

    function changeLock(uint64 lockDuration) external {
        config.lockDuration = lockDuration;
    }

    function simulateStake(address referrer, bool failAfterRegistration) external {
        IReferralRegistry(config.referralRegistry).registerFirstStake(msg.sender, referrer);
        if (failAfterRegistration) revert StakeFailed();
    }
}

contract ReferralRegistryTest is Test {
    address private constant ALICE = address(0xA11CE);
    address private constant BOB = address(0xB0B);
    address private constant CAROL = address(0xCA401);

    FINToken private token;
    ReferralRegistry private registry;
    RegistryPoolFixture private flexible;
    RegistryPoolFixture private locked;

    function setUp() public {
        token = new FINToken();
        registry = new ReferralRegistry(address(token), address(this));
        flexible = new RegistryPoolFixture(address(token), address(registry), 500, 0);
        locked = new RegistryPoolFixture(address(token), address(registry), 800, 300);
    }

    function testFreezeRequiresTwoDistinctValidPoolTypesAndEmitsEvents() public {
        vm.expectEmit(true, false, false, true, address(registry));
        emit IReferralRegistry.PoolAuthorized(address(flexible));
        registry.authorizePool(address(flexible));
        vm.expectRevert(IReferralRegistry.IncompleteRegistry.selector);
        registry.freeze();
        vm.expectRevert(IReferralRegistry.PoolAlreadyAuthorized.selector);
        registry.authorizePool(address(flexible));

        RegistryPoolFixture duplicateType = new RegistryPoolFixture(address(token), address(registry), 500, 0);
        vm.expectRevert(IReferralRegistry.InvalidPool.selector);
        registry.authorizePool(address(duplicateType));
        registry.authorizePool(address(locked));
        vm.expectRevert(IReferralRegistry.PoolLimit.selector);
        registry.authorizePool(address(duplicateType));

        locked.changeLock(299);
        vm.expectRevert(IReferralRegistry.InvalidPool.selector);
        registry.freeze();
        assertFalse(registry.frozen());
        locked.changeLock(300);

        vm.expectEmit(false, false, false, true, address(registry));
        emit IReferralRegistry.RegistryFrozen();
        registry.freeze();
        assertTrue(registry.frozen());
        assertTrue(registry.authorizedPools(address(flexible)));
        assertTrue(registry.authorizedPools(address(locked)));
        vm.expectRevert(IReferralRegistry.RegistryAlreadyFrozen.selector);
        registry.authorizePool(address(duplicateType));
        vm.expectRevert(IReferralRegistry.RegistryAlreadyFrozen.selector);
        registry.freeze();
    }

    function testRejectsWrongTokenRegistryTypeAndNonPool() public {
        address[5] memory invalid = [
            ALICE,
            address(token),
            address(new RegistryPoolFixture(ALICE, address(registry), 500, 0)),
            address(new RegistryPoolFixture(address(token), ALICE, 500, 0)),
            address(new RegistryPoolFixture(address(token), address(registry), 800, 0))
        ];
        for (uint256 i; i < invalid.length; ++i) {
            vm.expectRevert(IReferralRegistry.InvalidPool.selector);
            registry.authorizePool(invalid[i]);
            assertFalse(registry.authorizedPools(invalid[i]));
        }
    }

    function testAccessControlAndPreFreezeRegistration() public {
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, ALICE));
        vm.prank(ALICE);
        registry.authorizePool(address(flexible));
        vm.expectRevert(IReferralRegistry.RegistryNotFrozen.selector);
        registry.renounceOwnership();

        registry.authorizePool(address(flexible));
        vm.expectRevert(IReferralRegistry.RegistryNotFrozen.selector);
        flexible.simulateStake(address(0), false);
        registry.authorizePool(address(locked));

        registry.transferOwnership(ALICE);
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, ALICE));
        vm.prank(ALICE);
        registry.freeze();
        vm.prank(ALICE);
        registry.acceptOwnership();
        vm.prank(ALICE);
        registry.freeze();
        vm.prank(ALICE);
        registry.renounceOwnership();
        assertEq(registry.owner(), address(0));

        vm.expectRevert(IReferralRegistry.UnauthorizedPool.selector);
        registry.registerFirstStake(ALICE, address(0));
        vm.expectRevert(ReferralRegistry.InvalidUser.selector);
        vm.prank(address(flexible));
        registry.registerFirstStake(address(0), address(0));
    }

    function testFirstStakeWithoutReferrerIsFinalAcrossPools() public {
        freezeRegistry();
        vm.expectEmit(true, true, false, true, address(registry));
        emit IReferralRegistry.FirstStakeRegistered(ALICE, address(0));
        vm.prank(ALICE);
        flexible.simulateStake(address(0), false);
        assertTrue(registry.hasStaked(ALICE));
        vm.prank(BOB);
        locked.simulateStake(address(0), false);

        vm.expectRevert(IReferralRegistry.ReferrerChanged.selector);
        vm.prank(ALICE);
        locked.simulateStake(BOB, false);
        vm.recordLogs();
        vm.prank(ALICE);
        locked.simulateStake(address(0), false);
        assertEq(vm.getRecordedLogs().length, 0);
        assertEq(registry.referrerOf(ALICE), address(0));
    }

    function testBindingsRejectSelfForwardReferencesAndCycles() public {
        freezeRegistry();
        vm.expectRevert(IReferralRegistry.InvalidReferrer.selector);
        vm.prank(ALICE);
        flexible.simulateStake(ALICE, false);
        vm.expectRevert(IReferralRegistry.InvalidReferrer.selector);
        vm.prank(ALICE);
        flexible.simulateStake(BOB, false);

        vm.prank(ALICE);
        flexible.simulateStake(address(0), false);
        vm.expectEmit(true, true, false, true, address(registry));
        emit IReferralRegistry.FirstStakeRegistered(BOB, ALICE);
        vm.prank(BOB);
        locked.simulateStake(ALICE, false);
        vm.prank(CAROL);
        flexible.simulateStake(BOB, false);

        vm.recordLogs();
        vm.prank(BOB);
        flexible.simulateStake(ALICE, false);
        vm.prank(BOB);
        flexible.simulateStake(address(0), false);
        assertEq(vm.getRecordedLogs().length, 0);
        vm.expectRevert(IReferralRegistry.ReferrerChanged.selector);
        vm.prank(BOB);
        flexible.simulateStake(CAROL, false);
        vm.expectRevert(IReferralRegistry.ReferrerChanged.selector);
        vm.prank(ALICE);
        locked.simulateStake(CAROL, false);
        assertEq(registry.referrerOf(BOB), ALICE);
        assertEq(registry.referrerOf(CAROL), BOB);
    }

    function testPoolRevertRollsBackFirstStake() public {
        freezeRegistry();
        vm.prank(ALICE);
        flexible.simulateStake(address(0), false);
        vm.expectRevert(RegistryPoolFixture.StakeFailed.selector);
        vm.prank(BOB);
        locked.simulateStake(ALICE, true);
        assertFalse(registry.hasStaked(BOB));
        assertEq(registry.referrerOf(BOB), address(0));
        vm.expectRevert(IReferralRegistry.InvalidReferrer.selector);
        vm.prank(CAROL);
        flexible.simulateStake(BOB, false);
        vm.prank(BOB);
        flexible.simulateStake(address(0), false);
        assertTrue(registry.hasStaked(BOB));
        assertEq(registry.referrerOf(BOB), address(0));
    }

    function freezeRegistry() private {
        registry.authorizePool(address(locked));
        registry.authorizePool(address(flexible));
        registry.freeze();
    }
}
