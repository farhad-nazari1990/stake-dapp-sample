// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Script} from "forge-std/Script.sol";

/// @dev Runs the exact CLI transaction plan in Forge's fork simulation. Never broadcast this script.
contract SimulateDeployment is Script {
    struct Step {
        address target;
        bytes data;
    }

    function run() external {
        (address deployer, Step[] memory steps) = abi.decode(vm.envBytes("FIN_SIMULATION_PLAN"), (address, Step[]));
        vm.startBroadcast(deployer);
        for (uint256 i; i < steps.length; ++i) {
            Step memory step = steps[i];
            bytes memory data = step.data;
            if (step.target == address(0)) {
                address deployed;
                assembly ("memory-safe") {
                    deployed := create(0, add(data, 32), mload(data))
                }
                require(deployed != address(0), "deployment simulation failed");
            } else {
                (bool success, bytes memory result) = step.target.call(data);
                if (!success) {
                    assembly ("memory-safe") {
                        revert(add(result, 32), mload(result))
                    }
                }
            }
        }
        vm.stopBroadcast();
    }
}
