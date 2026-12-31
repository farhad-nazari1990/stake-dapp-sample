// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

struct Position {
    address owner;
    uint256 principal;
    uint256 accruedRewards;
    uint256 rewardRemainder;
    uint64 openedAt;
    uint64 unlockAt;
    uint64 lastAccrualTime;
    bool closed;
}

struct PoolConfig {
    address token;
    address referralRegistry;
    uint256 aprBps;
    uint256 referralBps;
    uint256 minStake;
    uint256 capacity;
    uint64 lockDuration;
    uint64 rewardStart;
    uint64 rewardEnd;
    uint256 maxActivePositions;
    bool depositsPaused;
    bool activated;
}

struct BudgetState {
    uint256 stakingFunded;
    uint256 stakingPaid;
    uint256 referralFunded;
    uint256 referralPaid;
    uint256 referralOutstanding;
}
