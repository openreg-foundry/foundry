import test from "node:test";
import assert from "node:assert/strict";
import { handleJsonRpcMessage, getPublicToolsList, PROTOCOL_VERSION } from "../src/index.mjs";

test("initialize returns MCP protocol version and tools capability", async () => {
  const res = await handleJsonRpcMessage({
    jsonrpc: "2.0",
    id: 1,
    method: "initialize",
    params: {},
  });
  assert.equal(res.result.protocolVersion, PROTOCOL_VERSION);
  assert.ok(res.result.capabilities.tools);
});

test("tools/list exposes all 5 OpenReg Foundry tools", async () => {
  const res = await handleJsonRpcMessage({
    jsonrpc: "2.0",
    id: 2,
    method: "tools/list",
  });
  assert.equal(res.result.tools.length, 5);
  assert.deepEqual(
    getPublicToolsList().map((t) => t.name),
    [
      "fda_510k_predicate_graph",
      "eu_eudamed_search",
      "clinicaltrials_device_intel",
      "cms_facility_deficiencies",
      "us_commercial_permits",
    ]
  );
});

test("tools/call routes to Apify edge executor and formats JSON response", async () => {
  let captured = null;
  const mockExec = async (opts) => {
    captured = opts;
    return [{ k_number: "K231290", predicate_devices: [{ id: "K210455" }] }];
  };

  const res = await handleJsonRpcMessage(
    {
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: {
        name: "fda_510k_predicate_graph",
        arguments: { kNumbers: ["K231290"] },
      },
    },
    { executeApifyActor: mockExec, token: "test_token" }
  );

  assert.equal(captured.actorSlug, "fda-510k-predicate-graph");
  assert.equal(captured.token, "test_token");
  const parsed = JSON.parse(res.result.content[0].text);
  assert.equal(parsed.count, 1);
  assert.equal(parsed.items[0].k_number, "K231290");
});

test("tools/call without APIFY_TOKEN returns actionable MCP error payload", async () => {
  const res = await handleJsonRpcMessage(
    {
      jsonrpc: "2.0",
      id: 4,
      method: "tools/call",
      params: { name: "us_commercial_permits", arguments: {} },
    },
    { token: "" }
  );
  assert.equal(res.result.isError, true);
  assert.match(res.result.content[0].text, /APIFY_TOKEN/);
});
