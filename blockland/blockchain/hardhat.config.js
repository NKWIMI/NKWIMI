// blockchain/hardhat.config.js
require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config();

const networks = {
  // Lets `npx hardhat node --port 7545` stand in for Ganache (same chain ID).
  hardhat: {
    chainId: 1337,
  },
  ganache: {
    url: "http://127.0.0.1:7545",
    chainId: 1337,
    accounts: process.env.PRIVATE_KEY ? [process.env.PRIVATE_KEY] : "remote",
  },
};

// Public test network for the hosted version. Values come from blockchain/.env
// (never put them in this file):
//   SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/<your-key>
//   SEPOLIA_PRIVATE_KEY=<private key of the registry wallet, funded with Sepolia ETH>
if (process.env.SEPOLIA_RPC_URL && process.env.SEPOLIA_PRIVATE_KEY) {
  networks.sepolia = {
    url: process.env.SEPOLIA_RPC_URL,
    chainId: 11155111,
    accounts: [process.env.SEPOLIA_PRIVATE_KEY],
  };
}

module.exports = {
  solidity: "0.8.9", // Match your contract version
  networks,
};
