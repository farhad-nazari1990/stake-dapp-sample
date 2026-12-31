// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {Ownable2Step} from "@openzeppelin/contracts/access/Ownable2Step.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {SafeCast} from "@openzeppelin/contracts/utils/math/SafeCast.sol";
import {IFaucet} from "./interfaces/IFaucet.sol";

contract Faucet is IFaucet, Ownable2Step, Pausable, ReentrancyGuard {
    using SafeERC20 for IERC20;
    using SafeCast for uint256;

    uint256 private constant CLAIM_AMOUNT = 1_000 ether;
    uint256 private constant LIFETIME_AMOUNT = 5 * CLAIM_AMOUNT;
    uint256 private constant COOLDOWN = 1 days;

    IERC20 private immutable token;
    mapping(address user => uint256 amount) public override totalClaimed;
    mapping(address user => uint256 timestamp) public override nextClaimAt;

    constructor(IERC20 claimToken, address initialOwner) Ownable(initialOwner) {
        if (address(claimToken).code.length == 0) revert InvalidToken();
        token = claimToken;
    }

    function claim() external override nonReentrant whenNotPaused returns (uint256 amount) {
        address user = msg.sender;
        uint256 claimed = totalClaimed[user];
        uint256 nextAt = nextClaimAt[user];
        if (claimed == LIFETIME_AMOUNT) revert LifetimeLimit();
        if (block.timestamp < nextAt) revert Cooldown(nextAt);
        if (token.balanceOf(address(this)) < CLAIM_AMOUNT) revert Exhausted();

        uint64 next = (block.timestamp + COOLDOWN).toUint64();
        claimed += CLAIM_AMOUNT;
        totalClaimed[user] = claimed;
        nextClaimAt[user] = next;
        token.safeTransfer(user, CLAIM_AMOUNT);
        emit FaucetClaimed(user, CLAIM_AMOUNT, claimed, next);
        return CLAIM_AMOUNT;
    }

    function claimable(address user) external view override returns (uint256) {
        if (
            paused() || totalClaimed[user] == LIFETIME_AMOUNT || block.timestamp < nextClaimAt[user]
                || token.balanceOf(address(this)) < CLAIM_AMOUNT
        ) return 0;
        return CLAIM_AMOUNT;
    }

    function pause() external override onlyOwner {
        _pause();
    }

    function unpause() external override onlyOwner {
        _unpause();
    }

    function renounceOwnership() public override onlyOwner whenNotPaused {
        super.renounceOwnership();
    }

    function paused() public view override(IFaucet, Pausable) returns (bool) {
        return super.paused();
    }
}
