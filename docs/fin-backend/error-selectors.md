# FIN contract error selectors

Extracted from the compiled Solidity 0.8.30 ABIs with `forge inspect <contract> errors --json` in the Foundry project.

## FINToken

| Error signature | Selector |
| --- | --- |
| `ERC20InsufficientAllowance(address,uint256,uint256)` | `0xfb8f41b2` |
| `ERC20InsufficientBalance(address,uint256,uint256)` | `0xe450d38c` |
| `ERC20InvalidApprover(address)` | `0xe602df05` |
| `ERC20InvalidReceiver(address)` | `0xec442f05` |
| `ERC20InvalidSender(address)` | `0x96c6fd1e` |
| `ERC20InvalidSpender(address)` | `0x94280d62` |

## Faucet

| Error signature | Selector |
| --- | --- |
| `Cooldown(uint256)` | `0xff658a1c` |
| `EnforcedPause()` | `0xd93c0665` |
| `Exhausted()` | `0x6f3d6c4f` |
| `ExpectedPause()` | `0x8dfc202b` |
| `InvalidToken()` | `0xc1ab6dc1` |
| `LifetimeLimit()` | `0x30db0d4a` |
| `OwnableInvalidOwner(address)` | `0x1e4fbdf7` |
| `OwnableUnauthorizedAccount(address)` | `0x118cdaa7` |
| `ReentrancyGuardReentrantCall()` | `0x3ee5aeb5` |
| `SafeCastOverflowedUintDowncast(uint8,uint256)` | `0x6dfcc650` |
| `SafeERC20FailedOperation(address)` | `0x5274afe7` |

## ReferralRegistry

| Error signature | Selector |
| --- | --- |
| `IncompleteRegistry()` | `0xf8ba0a96` |
| `InvalidPool()` | `0x2083cd40` |
| `InvalidReferrer()` | `0x61104228` |
| `InvalidToken()` | `0xc1ab6dc1` |
| `InvalidUser()` | `0xfd684c3b` |
| `OwnableInvalidOwner(address)` | `0x1e4fbdf7` |
| `OwnableUnauthorizedAccount(address)` | `0x118cdaa7` |
| `PoolAlreadyAuthorized()` | `0xcff69b56` |
| `PoolLimit()` | `0x942a2987` |
| `ReferrerChanged()` | `0x79adad23` |
| `RegistryAlreadyFrozen()` | `0xa4b301b1` |
| `RegistryNotFrozen()` | `0x61ba9dbd` |
| `UnauthorizedPool()` | `0xc9b13d82` |

## StakingPool

| Error signature | Selector |
| --- | --- |
| `AlreadyActivated()` | `0xef65161f` |
| `BelowMinimum()` | `0x860b82a9` |
| `CapacityExceeded()` | `0x9ff41fe0` |
| `DepositsNotPaused()` | `0xa4d3098c` |
| `DepositsPaused()` | `0xdeeb6943` |
| `DustPrincipal()` | `0x65ddadfa` |
| `InsufficientPrincipal()` | `0xd24a69a5` |
| `InvalidAmount()` | `0x2c5211c6` |
| `InvalidBudgets()` | `0xdf35f454` |
| `InvalidConfiguration()` | `0xc52a9bd3` |
| `InvalidPageLimit()` | `0xc4d56d48` |
| `LockBeyondEnd()` | `0xe423e2d0` |
| `NotPositionOwner()` | `0x70d645e3` |
| `OwnableInvalidOwner(address)` | `0x1e4fbdf7` |
| `OwnableUnauthorizedAccount(address)` | `0x118cdaa7` |
| `PoolInactive()` | `0x0f509b11` |
| `PositionLocked(uint64)` | `0x46546885` |
| `ReentrancyGuardReentrantCall()` | `0x3ee5aeb5` |
| `RegistryNotFrozen()` | `0x61ba9dbd` |
| `RewardPeriodEnded()` | `0x216038b7` |
| `SafeCastOverflowedUintDowncast(uint8,uint256)` | `0x6dfcc650` |
| `SafeERC20FailedOperation(address)` | `0x5274afe7` |
| `TooManyPositions()` | `0x8431a15a` |
| `UnauthorizedPool()` | `0xc9b13d82` |
| `UnknownPosition()` | `0x64a33e94` |
| `ZeroReward()` | `0x9c1b2784` |
