// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

interface IFaucet {
    error InvalidToken();
    error Cooldown(uint256 nextAt);
    error LifetimeLimit();
    error Exhausted();

    event FaucetClaimed(address indexed user, uint256 amount, uint256 lifetimeClaimed, uint64 nextClaimAt);

    function claim() external returns (uint256 amount);
    function totalClaimed(address user) external view returns (uint256);
    function nextClaimAt(address user) external view returns (uint256);
    function claimable(address user) external view returns (uint256);
    function pause() external;
    function unpause() external;
    function paused() external view returns (bool);
}
