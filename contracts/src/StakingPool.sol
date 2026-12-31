// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {Ownable2Step} from "@openzeppelin/contracts/access/Ownable2Step.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {SafeCast} from "@openzeppelin/contracts/utils/math/SafeCast.sol";
import {EnumerableSet} from "@openzeppelin/contracts/utils/structs/EnumerableSet.sol";
import {IReferralRegistry} from "./interfaces/IReferralRegistry.sol";
import {IStakingPool} from "./interfaces/IStakingPool.sol";
import {Position, PoolConfig, BudgetState} from "./interfaces/FINTypes.sol";

contract StakingPool is IStakingPool, Ownable2Step, ReentrancyGuard {
    using SafeERC20 for IERC20;
    using SafeCast for uint256;
    using EnumerableSet for EnumerableSet.UintSet;

    error InvalidConfiguration();
    error DepositsNotPaused();

    uint256 private constant BPS = 10_000;
    uint256 private constant REFERRAL_BPS = 1_000;
    uint256 private constant YEAR = 365 days;
    uint256 private constant DENOMINATOR = YEAR * BPS;
    uint256 private constant CAPACITY = 5_000_000 ether;
    uint256 private constant MINIMUM = 10 ether;
    uint256 private constant MAX_ACTIVE = 10;

    IERC20 private immutable token;
    IReferralRegistry private immutable registry;
    uint256 private immutable aprBps;
    uint64 private immutable lockDuration;
    uint256 private immutable stakingBudget;
    uint256 private immutable referralBudget;

    uint64 private rewardStart;
    uint64 private rewardEnd;
    bool private depositsPaused;
    BudgetState private budgets;
    uint256 private lastId;
    mapping(uint256 => Position) private positions;
    mapping(address => uint256[]) private history;
    mapping(address => EnumerableSet.UintSet) private active;
    mapping(address => address) private referrers;
    mapping(address => uint256) private referralCarry;

    uint256 public override totalStaked;
    mapping(address => uint256) public override totalStakedBy;
    mapping(address => uint256) public override claimableReferralRewards;

    constructor(IERC20 fin, IReferralRegistry referrals, bool locked, address initialOwner) Ownable(initialOwner) {
        if (address(fin).code.length == 0 || address(referrals).code.length == 0) revert InvalidConfiguration();
        token = fin;
        registry = referrals;
        aprBps = locked ? 800 : 500;
        lockDuration = locked ? 300 : 0;
        stakingBudget = locked ? 500_000 ether : 300_000 ether;
        referralBudget = locked ? 60_000 ether : 40_000 ether;
        uint256 maxRewards = CAPACITY * aprBps / BPS;
        if (stakingBudget < maxRewards || referralBudget < maxRewards * REFERRAL_BPS / BPS) revert InvalidBudgets();
    }

    function fundBudgets(uint256 stakingAmount, uint256 referralAmount) external override nonReentrant onlyOwner {
        if (rewardEnd != 0) revert AlreadyActivated();
        if (stakingAmount == 0 && referralAmount == 0) revert InvalidAmount();
        if (
            stakingAmount > stakingBudget - budgets.stakingFunded
                || referralAmount > referralBudget - budgets.referralFunded
        ) revert InvalidBudgets();

        budgets.stakingFunded += stakingAmount;
        budgets.referralFunded += referralAmount;
        receiveTokens(stakingAmount + referralAmount);
        emit BudgetsFunded(msg.sender, stakingAmount, referralAmount);
    }

    function activate() external override nonReentrant onlyOwner {
        if (rewardEnd != 0) revert AlreadyActivated();
        if (!registry.frozen()) revert IReferralRegistry.RegistryNotFrozen();
        // Freeze checks the token and pool type of each authorized address.
        if (!registry.authorizedPools(address(this))) revert IReferralRegistry.UnauthorizedPool();
        if (
            budgets.stakingFunded != stakingBudget || budgets.referralFunded != referralBudget
                || token.balanceOf(address(this)) < stakingBudget + referralBudget
        ) revert InvalidBudgets();

        rewardStart = block.timestamp.toUint64();
        rewardEnd = (block.timestamp + YEAR).toUint64();
        emit PoolActivated(rewardStart, rewardEnd, aprBps);
    }

    function renounceOwnership() public override onlyOwner {
        if (rewardEnd == 0) revert PoolInactive();
        if (depositsPaused) revert DepositsPaused();
        super.renounceOwnership();
    }

    function pauseDeposits() external override onlyOwner {
        if (depositsPaused) revert DepositsPaused();
        depositsPaused = true;
        emit DepositsPauseChanged(true);
    }

    function unpauseDeposits() external override onlyOwner {
        if (!depositsPaused) revert DepositsNotPaused();
        depositsPaused = false;
        emit DepositsPauseChanged(false);
    }

    function stake(uint256 amount, address referrer) external override nonReentrant returns (uint256 positionId) {
        if (rewardEnd == 0) revert PoolInactive();
        if (depositsPaused) revert DepositsPaused();
        if (block.timestamp >= rewardEnd) revert RewardPeriodEnded();
        uint64 nowAt = block.timestamp.toUint64();
        uint64 unlockAt = nowAt + lockDuration;
        if (unlockAt > rewardEnd) revert LockBeyondEnd();
        if (amount == 0) revert InvalidAmount();
        if (amount < MINIMUM) revert BelowMinimum();
        if (amount > CAPACITY - totalStaked) revert CapacityExceeded();
        if (active[msg.sender].length() >= MAX_ACTIVE) revert TooManyPositions();

        positionId = ++lastId;
        positions[positionId] = Position(msg.sender, amount, 0, 0, nowAt, unlockAt, nowAt, false);
        history[msg.sender].push(positionId);
        active[msg.sender].add(positionId);
        totalStaked += amount;
        totalStakedBy[msg.sender] += amount;

        registry.registerFirstStake(msg.sender, referrer);
        referrers[msg.sender] = registry.referrerOf(msg.sender);
        receiveTokens(amount);
        emit Staked(msg.sender, positionId, amount, unlockAt);
    }

    function receiveTokens(uint256 amount) private {
        uint256 beforeBalance = token.balanceOf(address(this));
        token.safeTransferFrom(msg.sender, address(this), amount);
        if (token.balanceOf(address(this)) != beforeBalance + amount) revert InvalidAmount();
    }

    function withdraw(uint256 positionId, uint256 amount) external override nonReentrant {
        Position storage p = ownedPosition(positionId);
        if (amount == 0) revert InvalidAmount();
        if (amount > p.principal) revert InsufficientPrincipal();
        if (block.timestamp < p.unlockAt) revert PositionLocked(p.unlockAt);
        uint256 remaining = p.principal - amount;
        if (remaining != 0 && remaining < MINIMUM) revert DustPrincipal();

        settle(p);
        p.principal = remaining;
        totalStaked -= amount;
        totalStakedBy[msg.sender] -= amount;
        emit Withdrawn(msg.sender, positionId, amount, remaining);
        if (remaining == 0) {
            p.closed = true;
            p.rewardRemainder = 0;
            active[msg.sender].remove(positionId);
            emit PositionClosed(msg.sender, positionId, p.accruedRewards);
        }
        token.safeTransfer(msg.sender, amount);
    }

    function claim(uint256 positionId) external override nonReentrant returns (uint256 reward) {
        Position storage p = ownedPosition(positionId);
        settle(p);
        reward = p.accruedRewards;
        if (reward == 0) revert ZeroReward();
        if (reward > budgets.stakingFunded - budgets.stakingPaid) revert InvalidBudgets();
        p.accruedRewards = 0;
        budgets.stakingPaid += reward;
        emit RewardClaimed(msg.sender, positionId, reward);

        address referrer = referrers[msg.sender];
        if (referrer != address(0)) {
            uint256 numerator = reward * REFERRAL_BPS + referralCarry[referrer];
            referralCarry[referrer] = numerator % BPS;
            uint256 credit = numerator / BPS;
            if (credit != 0) {
                budgets.referralOutstanding += credit;
                if (budgets.referralOutstanding > budgets.referralFunded - budgets.referralPaid) {
                    revert InvalidBudgets();
                }
                claimableReferralRewards[referrer] += credit;
                emit ReferralRewardAccrued(referrer, msg.sender, positionId, credit);
            }
        }
        token.safeTransfer(msg.sender, reward);
    }

    function claimReferralRewards() external override nonReentrant returns (uint256 reward) {
        reward = claimableReferralRewards[msg.sender];
        if (reward == 0) revert ZeroReward();
        claimableReferralRewards[msg.sender] = 0;
        budgets.referralOutstanding -= reward;
        budgets.referralPaid += reward;
        emit ReferralRewardClaimed(msg.sender, reward);
        token.safeTransfer(msg.sender, reward);
    }

    function position(uint256 id) private view returns (Position storage p) {
        p = positions[id];
        if (p.owner == address(0)) revert UnknownPosition();
    }

    function ownedPosition(uint256 id) private view returns (Position storage p) {
        p = position(id);
        if (p.owner != msg.sender) revert NotPositionOwner();
    }

    function preview(Position storage p) private view returns (uint256 accrued, uint256 carry, uint64 through) {
        if (p.closed) return (p.accruedRewards, 0, p.lastAccrualTime);
        through = block.timestamp >= rewardEnd ? rewardEnd : block.timestamp.toUint64();
        // At most 5e24 * 800 * 31,536,000 + D - 1 < 2^117.
        uint256 numerator = p.principal * aprBps * (through - p.lastAccrualTime) + p.rewardRemainder;
        accrued = p.accruedRewards + numerator / DENOMINATOR;
        carry = numerator % DENOMINATOR;
    }

    function settle(Position storage p) private {
        (p.accruedRewards, p.rewardRemainder, p.lastAccrualTime) = preview(p);
    }

    function getPosition(uint256 id) external view override returns (Position memory) {
        return position(id);
    }

    function earned(uint256 id) external view override returns (uint256 accrued) {
        (accrued,,) = preview(position(id));
    }

    function withdrawable(uint256 id) external view override returns (uint256) {
        Position storage p = position(id);
        return block.timestamp >= p.unlockAt ? p.principal : 0;
    }

    function activePositionCount(address user) external view override returns (uint256) {
        return active[user].length();
    }

    function activePositionIds(address user) external view override returns (uint256[] memory) {
        return active[user].values();
    }

    function positionIds(address user, uint256 offset, uint256 limit)
        external
        view
        override
        returns (uint256[] memory ids)
    {
        if (limit == 0 || limit > 100) revert InvalidPageLimit();
        uint256 length = history[user].length;
        if (offset >= length) return new uint256[](0);
        uint256 count = length - offset;
        if (count > limit) count = limit;
        ids = new uint256[](count);
        for (uint256 i; i < count; ++i) {
            ids[i] = history[user][offset + i];
        }
    }

    function getPoolConfig() external view override returns (PoolConfig memory) {
        return PoolConfig(
            address(token),
            address(registry),
            aprBps,
            REFERRAL_BPS,
            MINIMUM,
            CAPACITY,
            lockDuration,
            rewardStart,
            rewardEnd,
            MAX_ACTIVE,
            depositsPaused,
            rewardEnd != 0
        );
    }

    function getBudgetState() external view override returns (BudgetState memory) {
        return budgets;
    }
}
