/**
 * Demo client for the Sequential Thinking MCP Server.
 * 
 * This script:
 *  - Spawns the MCP server via NPX
 *  - Performs the MCP handshake using the SDK
 *  - Lists available tools
 *  - Calls the sequential_thinking tool with a sample payload
 *  - Prints the result and exits gracefully
 * 
 * Requirements:
 *  - Node.js >= 18
 *  - Dev dependency: @modelcontextprotocol/sdk (installed)
 *  - Network not required (server runs over stdio)
 */

import { setTimeout as delay } from "node:timers/promises";
import process from "node:process";
import { fileURLToPath } from "node:url";
import path from "node:path";

// Import the MCP SDK client and stdio transport
// Using explicit .js paths for ESM compatibility.
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

async function main() {
  // Increase stdio buffer
  process.stdin.setMaxListeners(50);
  process.stdout.setMaxListeners(50);

  const transport = new StdioClientTransport({
    command: "npx",
    args: ["-y", "@modelcontextprotocol/server-sequential-thinking"],
    env: {
      ...process.env,
      NO_COLOR: "1"
      // DISABLE_THOUGHT_LOGGING: "true", // Uncomment to disable verbose thought logs from the server
    },
    cwd: process.cwd()
  });

  const client = new Client(
    { name: "blackbox-demo-client", version: "1.0.0" },
    { capabilities: {} }
  );

  const shutdown = async () => {
    try {
      await client.close();
    } catch (e) {
      // ignore
    }
  };

  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
  process.on("beforeExit", shutdown);

  console.log("[MCP] Connecting to Sequential Thinking server...");
  await client.connect(transport);

  console.log("[MCP] Connected. Listing tools...");
  const tools = await client.listTools();
  console.log("[MCP] Tools available:\n", JSON.stringify(tools, null, 2));

  // Find the sequential_thinking tool by name (robust check)
  const seqTool = (tools?.tools || []).find(t => t?.name === "sequentialthinking");
  if (!seqTool) {
    throw new Error("sequential_thinking tool not found on the server");
  }

  // Prepare a sample call demonstrating the tool
  const sampleArgs = {
    thought: "Outline a plan to implement binary search on a sorted array.",
    nextThoughtNeeded: true,
    thoughtNumber: 1,
    totalThoughts: 3,
    isRevision: false,
    needsMoreThoughts: true
  };

  console.log("[MCP] Calling sequential_thinking with arguments:\n", JSON.stringify(sampleArgs, null, 2));
  const result = await client.callTool({
    name: "sequentialthinking",
    arguments: sampleArgs
  });

  console.log("[MCP] sequential_thinking result:\n", JSON.stringify(result, null, 2));

  // Graceful delay to allow any final logs to flush
  await delay(250);

  await shutdown();
  console.log("[MCP] Demo completed successfully.");
}

main().catch(async (err) => {
  console.error("[MCP] Demo failed with error:");
  console.error(err?.stack || err?.message || String(err));
  // Attempt a best-effort shutdown
  try {
    // No-op: client may not exist if failure was early
  } catch (_) {
    // ignore
  }
  process.exit(1);
});
