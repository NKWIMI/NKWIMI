const hre = require("hardhat");
     const fs = require("fs");
     const path = require("path");
     // Project root (blockland/), two levels up from blockchain/scripts/
     const ABI_OUT = path.join(__dirname, "..", "..", "abi.json");

     async function main() {
       const LandRegistry = await hre.ethers.getContractFactory("LandRegistry");
       const abi = LandRegistry.interface.formatJson();
       fs.writeFileSync(ABI_OUT, abi);
       console.log("✅ ABI saved to", ABI_OUT);
     }

     main().catch((error) => {
       console.error("❌ ABI export failed:", error);
       process.exitCode = 1;
     });