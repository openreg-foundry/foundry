/**
 * OpenReg Foundry — Edge-Metered MCP Server (JSON-RPC 2.0 over stdio)
 *
 * Routes every tool call to the corresponding Pay-Per-Event Apify Actor so
 * billing, rate limits, and usage metering are enforced cleanly at the edge.
 */

import readline from "node:readline";

export const PROTOCOL_VERSION = "2024-11-05";
export const SERVER_INFO = {
  name: "openreg-foundry-mcp",
  version: "1.0.0",
};

export const TOOL_DEFINITIONS = [
  {
    name: "fda_510k_predicate_graph",
    actorSlug: "fda-510k-predicate-graph",
    description:
      "Extract structured FDA 510(k) predicate device trees (K/DEN/P numbers) directly from official 510(k) Summary PDFs, flag 21 CFR 807.93 Statements, and join openFDA MAUDE passive-surveillance problem counts & recalls.",
    inputSchema: {
      type: "object",
      properties: {
        kNumbers: {
          type: "array",
          items: { type: "string" },
          description: "Specific FDA 510(k) K-numbers (e.g., ['K231290']).",
        },
        productCodes: {
          type: "array",
          items: { type: "string" },
          description: "3-letter FDA product codes (e.g., ['QIH', 'QAS']).",
        },
        applicantQuery: { type: "string", description: "Applicant/manufacturer name filter." },
        decisionDateFrom: { type: "string", description: "YYYY-MM-DD lower bound." },
        extractPdfPredicates: { type: "boolean", default: true },
        includeMaudeTrends: { type: "boolean", default: true },
        includeRecalls: { type: "boolean", default: true },
        maxRecords: { type: "integer", default: 10, minimum: 1, maximum: 200 },
      },
    },
  },
  {
    name: "eu_eudamed_search",
    actorSlug: "eu-eudamed-device-extractor",
    description:
      "Search official European Commission EUDAMED public medical device UDI-DI records or Economic Operators (Manufacturers, Authorized Representatives, Importers with SRN).",
    inputSchema: {
      type: "object",
      properties: {
        mode: { type: "string", enum: ["devices", "actors"], default: "devices" },
        searchQuery: { type: "string", description: "Device trade name, UDI-DI, or company name." },
        countryIso2: { type: "string", description: "Optional ISO-2 country filter (DE, NL, FR, US)." },
        riskClass: { type: "string", description: "Optional MDR/IVDR risk class filter." },
        maxRecords: { type: "integer", default: 25, minimum: 1, maximum: 200 },
      },
    },
  },
  {
    name: "clinicaltrials_device_intel",
    actorSlug: "clinicaltrials-device-intel",
    description:
      "Query ClinicalTrials.gov API v2 filtered strictly to Medical Device interventional studies: NCT IDs, lead sponsors, device interventions, primary completion dates, and serious adverse event counts.",
    inputSchema: {
      type: "object",
      properties: {
        queryTerm: { type: "string", description: "Device technology, condition, or keyword." },
        sponsor: { type: "string", description: "Optional lead sponsor filter." },
        statuses: {
          type: "array",
          items: { type: "string" },
          description: "Statuses such as RECRUITING, ACTIVE_NOT_RECRUITING, COMPLETED.",
        },
        deviceInterventionsOnly: { type: "boolean", default: true },
        maxRecords: { type: "integer", default: 25, minimum: 1, maximum: 200 },
      },
    },
  },
  {
    name: "cms_facility_deficiencies",
    actorSlug: "cms-facility-deficiencies",
    description:
      "Query official CMS Provider Data Catalog health deficiency citations (r5ix-sfxw) joined with facility star ratings, beds, ownership, and phone numbers (4pq5-n9py).",
    inputSchema: {
      type: "object",
      properties: {
        states: {
          type: "array",
          items: { type: "string" },
          description: "2-letter US state codes (e.g., ['TX', 'FL']).",
        },
        minSeverityCodes: {
          type: "array",
          items: { type: "string" },
          description: "Scope & severity letters (G-I Actual Harm; J-L Immediate Jeopardy).",
        },
        surveyDateFrom: { type: "string", description: "YYYY-MM-DD lower bound." },
        enrichWithProviderInfo: { type: "boolean", default: true },
        maxRecords: { type: "integer", default: 50, minimum: 1, maximum: 500 },
      },
    },
  },
  {
    name: "us_commercial_permits",
    actorSlug: "us-commercial-permits-unified",
    description:
      "Query unified US commercial building permits from official Socrata Open Data APIs (NYC, Chicago, Austin, Seattle, San Francisco) normalized into one schema with inferred trades (HVAC, Solar, Electrical, TI).",
    inputSchema: {
      type: "object",
      properties: {
        cities: {
          type: "array",
          items: { type: "string" },
          description: "Subset of ['nyc', 'chicago', 'austin', 'seattle', 'san_francisco'].",
        },
        minValuationUsd: { type: "integer", default: 250000 },
        commercialOnly: { type: "boolean", default: true },
        tradeFilter: {
          type: "array",
          items: { type: "string" },
          description: "Filter by inferred trades (hvac, solar, electrical, plumbing, tenant_improvement).",
        },
        maxRecordsPerCity: { type: "integer", default: 20, minimum: 1, maximum: 100 },
      },
    },
  },
];

export function getPublicToolsList() {
  return TOOL_DEFINITIONS.map(({ name, description, inputSchema }) => ({
    name,
    description,
    inputSchema,
  }));
}

export async function executeApifyActor({
  actorSlug,
  input,
  token = process.env.APIFY_TOKEN,
  username = process.env.APIFY_USERNAME || "openreg-foundry",
  fetchImpl = fetch,
}) {
  if (!token) {
    throw new Error(
      "Missing APIFY_TOKEN environment variable. Create a free/paid token at https://console.apify.com/account/integrations to run metered OpenReg Foundry tools."
    );
  }

  const actorRef = `${username}~${actorSlug}`;
  const url = `https://api.apify.com/v2/acts/${encodeURIComponent(actorRef)}/run-sync-get-dataset-items?token=${encodeURIComponent(token)}&format=json&clean=true`;

  const resp = await fetchImpl(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input || {}),
  });

  if (!resp.ok) {
    const bodyText = await resp.text().catch(() => "");
    throw new Error(`Apify actor ${actorRef} failed with HTTP ${resp.status}: ${bodyText.slice(0, 300)}`);
  }

  return resp.json();
}

export async function handleJsonRpcMessage(msg, deps = {}) {
  if (!msg || typeof msg !== "object" || msg.jsonrpc !== "2.0") {
    return {
      jsonrpc: "2.0",
      id: msg?.id ?? null,
      error: { code: -32600, message: "Invalid JSON-RPC 2.0 request" },
    };
  }

  const { id, method, params } = msg;

  // Notifications without an id require no response
  if (id === undefined && method?.startsWith("notifications/")) {
    return null;
  }

  if (method === "initialize") {
    return {
      jsonrpc: "2.0",
      id,
      result: {
        protocolVersion: PROTOCOL_VERSION,
        capabilities: { tools: {} },
        serverInfo: SERVER_INFO,
      },
    };
  }

  if (method === "ping") {
    return { jsonrpc: "2.0", id, result: {} };
  }

  if (method === "tools/list") {
    return {
      jsonrpc: "2.0",
      id,
      result: { tools: getPublicToolsList() },
    };
  }

  if (method === "tools/call") {
    const toolName = params?.name;
    const args = params?.arguments || {};
    const tool = TOOL_DEFINITIONS.find((t) => t.name === toolName);
    if (!tool) {
      return {
        jsonrpc: "2.0",
        id,
        error: { code: -32602, message: `Unknown tool: ${toolName}` },
      };
    }

    try {
      const executor = deps.executeApifyActor || executeApifyActor;
      const items = await executor({
        actorSlug: tool.actorSlug,
        input: args,
        token: deps.token ?? process.env.APIFY_TOKEN,
        username: deps.username ?? process.env.APIFY_USERNAME ?? "openreg-foundry",
        fetchImpl: deps.fetchImpl || fetch,
      });
      return {
        jsonrpc: "2.0",
        id,
        result: {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  tool: tool.name,
                  count: Array.isArray(items) ? items.length : 1,
                  items,
                },
                null,
                2
              ),
            },
          ],
        },
      };
    } catch (err) {
      return {
        jsonrpc: "2.0",
        id,
        result: {
          isError: true,
          content: [{ type: "text", text: err instanceof Error ? err.message : String(err) }],
        },
      };
    }
  }

  return {
    jsonrpc: "2.0",
    id,
    error: { code: -32601, message: `Method not found: ${method}` },
  };
}

export function startStdioServer() {
  const rl = readline.createInterface({
    input: process.stdin,
    crlfDelay: Infinity,
  });

  rl.on("line", async (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    let parsed;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      process.stdout.write(
        JSON.stringify({
          jsonrpc: "2.0",
          id: null,
          error: { code: -32700, message: "Parse error" },
        }) + "\n"
      );
      return;
    }

    const response = await handleJsonRpcMessage(parsed);
    if (response !== null) {
      process.stdout.write(JSON.stringify(response) + "\n");
    }
  });
}

// Run when invoked directly via CLI
if (process.argv[1] && import.meta.url.endsWith(process.argv[1].replace(/^.*\//, ""))) {
  startStdioServer();
}
