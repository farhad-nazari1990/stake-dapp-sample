// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Math} from "@openzeppelin/contracts/utils/math/Math.sol";
import {Test} from "forge-std/Test.sol";

contract ToolchainTest is Test {
    function testFuzz_CompilesAndRunsImports(uint128 value) public pure {
        assertEq(Math.mulDiv(value, 3, 3), value);
    }
}
