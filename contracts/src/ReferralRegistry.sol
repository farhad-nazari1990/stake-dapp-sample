// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {Ownable2Step} from "@openzeppelin/contracts/access/Ownable2Step.sol";
import {PoolConfig} from "./interfaces/FINTypes.sol";
import {IReferralRegistry} from "./interfaces/IReferralRegistry.sol";
import {IStakingPool} from "./interfaces/IStakingPool.sol";

contract ReferralRegistry is IReferralRegistry, Ownable2Step {
    error InvalidToken();
    error InvalidUser();

    address private immutable token;
    address private flexiblePool;
    address private lockedPool;

    bool public override frozen;
    mapping(address pool => bool authorized) public override authorizedPools;
    mapping(address user => bool staked) public override hasStaked;
    mapping(address user => address referrer) public override referrerOf;

    constructor(address expectedToken, address initialOwner) Ownable(initialOwner) {
        if (expectedToken.code.length == 0) revert InvalidToken();
        token = expectedToken;
    }

    function authorizePool(address pool) external override onlyOwner {
        if (frozen) revert RegistryAlreadyFrozen();
        if (authorizedPools[pool]) revert PoolAlreadyAuthorized();
        if (flexiblePool != address(0) && lockedPool != address(0)) revert PoolLimit();

        if (isLockedPool(pool)) {
            if (lockedPool != address(0)) revert InvalidPool();
            lockedPool = pool;
        } else {
            if (flexiblePool != address(0)) revert InvalidPool();
            flexiblePool = pool;
        }
        authorizedPools[pool] = true;
        emit PoolAuthorized(pool);
    }

    function freeze() external override onlyOwner {
        if (frozen) revert RegistryAlreadyFrozen();
        if (flexiblePool == address(0) || lockedPool == address(0)) revert IncompleteRegistry();
        if (isLockedPool(flexiblePool) || !isLockedPool(lockedPool)) revert InvalidPool();

        frozen = true;
        emit RegistryFrozen();
    }

    function registerFirstStake(address user, address referrer) external override {
        if (!authorizedPools[msg.sender]) revert UnauthorizedPool();
        if (!frozen) revert RegistryNotFrozen();
        if (user == address(0)) revert InvalidUser();

        if (hasStaked[user]) {
            if (referrer != address(0) && referrer != referrerOf[user]) revert ReferrerChanged();
            return;
        }

        // Every nonzero edge points to an earlier first stake, so cycles cannot form.
        if (referrer != address(0) && (referrer == user || !hasStaked[referrer])) revert InvalidReferrer();

        hasStaked[user] = true;
        referrerOf[user] = referrer;
        emit FirstStakeRegistered(user, referrer);
    }

    function renounceOwnership() public override onlyOwner {
        if (!frozen) revert RegistryNotFrozen();
        super.renounceOwnership();
    }

    function isLockedPool(address pool) private view returns (bool) {
        if (pool.code.length == 0) revert InvalidPool();
        try IStakingPool(pool).getPoolConfig() returns (PoolConfig memory config) {
            if (config.token != token || config.referralRegistry != address(this)) revert InvalidPool();
            if (config.aprBps == 800 && config.lockDuration == 300) return true;
            if (config.aprBps == 500 && config.lockDuration == 0) return false;
            revert InvalidPool();
        } catch {
            revert InvalidPool();
        }
    }
}
