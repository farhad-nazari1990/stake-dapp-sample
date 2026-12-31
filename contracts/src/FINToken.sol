// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {IFINToken} from "./interfaces/IFINToken.sol";

contract FINToken is ERC20, IFINToken {
    constructor() ERC20("Forest Ledger", "FIN") {
        _mint(msg.sender, 10_000_000 ether);
    }
}
