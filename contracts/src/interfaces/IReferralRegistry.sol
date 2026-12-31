// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

interface IReferralRegistry {
    error InvalidPool();
    error PoolAlreadyAuthorized();
    error PoolLimit();
    error IncompleteRegistry();
    error UnauthorizedPool();
    error RegistryAlreadyFrozen();
    error RegistryNotFrozen();
    error InvalidReferrer();
    error ReferrerChanged();

    event FirstStakeRegistered(address indexed user, address indexed referrer);
    event PoolAuthorized(address indexed pool);
    event RegistryFrozen();

    function authorizePool(address pool) external;
    function freeze() external;
    function frozen() external view returns (bool);
    function authorizedPools(address pool) external view returns (bool);
    function hasStaked(address user) external view returns (bool);
    function referrerOf(address user) external view returns (address);
    function registerFirstStake(address user, address referrer) external;
}
