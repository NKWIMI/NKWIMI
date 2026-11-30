const hre = require("hardhat");
     const fs = require("fs");
     const path = require("path");
     // Project root (blockland/), two levels up from blockchain/scripts/
     const ABI_OUT = path.join(__dirname, "..", "..", "abi.json");

     async function main() {
       // ✅ Check the network and chain ID before deployment
       const network = await hre.ethers.provider.getNetwork();
       console.log("✅ Using Network:", network.name);
       console.log("✅ Chain ID:", network.chainId);

       // ✅ Deploy the contract
       const LandRegistry = await hre.ethers.getContractFactory("LandRegistry");
       const landRegistry = await LandRegistry.deploy();

       await landRegistry.waitForDeployment();
       const contractAddress = await landRegistry.getAddress();
       console.log("✅ LandRegistry deployed to:", contractAddress);
       const receipt = await landRegistry.deploymentTransaction().wait();

       // ✅ Save contract address (and, for public networks, the start block) for .env
       console.log(`Update your .env with: CONTRACT_ADDRESS=${contractAddress}`);
       console.log(`On a public network also set: EXPLORER_START_BLOCK=${receipt.blockNumber}`);

       // ✅ Save ABI for Django app
       const abi = LandRegistry.interface.formatJson();
       fs.writeFileSync(ABI_OUT, abi);
       console.log("✅ ABI saved to", ABI_OUT);
     }

     main().catch((error) => {
       console.error("❌ Deployment failed:", error);
       process.exitCode = 1;
     });