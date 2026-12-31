// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Position, PoolConfig, BudgetState} from "./FINTypes.sol";

interface IStakingPool {
    error InvalidAmount();
    error BelowMinimum();
    error DustPrincipal();
    error CapacityExceeded();
    error TooManyPositions();
    error UnknownPosition();
    error NotPositionOwner();
    error PositionLocked(uint64 unlockAt);
    error InsufficientPrincipal();
    error DepositsPaused();
    error PoolInactive();
    error RewardPeriodEnded();
    error LockBeyondEnd();
    error ZeroReward();
    error InvalidBudgets();
    error AlreadyActivated();
    error InvalidPageLimit();

    event BudgetsFunded(address indexed funder, uint256 stakingAmount, uint256 referralAmount);
    event PoolActivated(uint64 rewardStart, uint64 rewardEnd, uint256 aprBps);
    event DepositsPauseChanged(bool paused);
    event Staked(address indexed user, uint256 indexed positionId, uint256 amount, uint64 unlockAt);
    event Withdrawn(address indexed user, uint256 indexed positionId, uint256 amount, uint256 remainingPrincipal);
    event PositionClosed(address indexed user, uint256 indexed positionId, uint256 unclaimedRewards);
    event RewardClaimed(address indexed user, uint256 indexed positionId, uint256 amount);
    event ReferralRewardAccrued(
        address indexed referrer, address indexed referredUser, uint256 indexed positionId, uint256 amount
    );
    event ReferralRewardClaimed(address indexed referrer, uint256 amount);

    function stake(uint256 amount, address referrer) external returns (uint256 positionId);
    function withdraw(uint256 positionId, uint256 amount) external;
    function claim(uint256 positionId) external returns (uint256 reward);
    function claimReferralRewards() external returns (uint256 reward);
    function fundBudgets(uint256 stakingAmount, uint256 referralAmount) external;
    function activate() external;
    function pauseDeposits() external;
    function unpauseDeposits() external;
    function getPosition(uint256 positionId) external view returns (Position memory);
    function earned(uint256 positionId) external view returns (uint256);
    function withdrawable(uint256 positionId) external view returns (uint256);
    function totalStaked() external view returns (uint256);
    function totalStakedBy(address user) external view returns (uint256);
    function activePositionCount(address user) external view returns (uint256);
    function claimableReferralRewards(address referrer) external view returns (uint256);
    function activePositionIds(address user) external view returns (uint256[] memory);
    function positionIds(address user, uint256 offset, uint256 limit) external view returns (uint256[] memory);
    function getPoolConfig() external view returns (PoolConfig memory);
    function getBudgetState() external view returns (BudgetState memory);
}
