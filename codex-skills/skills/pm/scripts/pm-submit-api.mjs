#!/usr/bin/env node

/**
 * PM项目管理平台 API submitter.
 *
 * The API contract is deliberately kept in one place so every installation
 * uses the same fast submission and persistence-verification behavior.
 * Authentication is supplied through a private runtime header or token;
 * secrets are never stored in this skill.
 */

import fs from "node:fs/promises";
import { existsSync } from "node:fs";
import process from "node:process";
import { performance } from "node:perf_hooks";

const siteUrl = (process.env.PM_BASE_URL || "").replace(/\/$/, "");
const apiBaseUrl = (process.env.PM_API_BASE_URL || `${siteUrl}/api/v1/platform`).replace(/\/$/, "");
const createPath = process.env.PM_API_CREATE_PATH || "/quality/bugs";
const listPath = process.env.PM_API_LIST_PATH || "/quality/bugs";
const detailPath = process.env.PM_API_DETAIL_PATH || "/quality/bugs/{id}";
const uploadPath = process.env.PM_API_UPLOAD_PATH || "/quality/bugs/materials/upload";
const requirementLookupPath = process.env.PM_API_REQUIREMENT_LOOKUP_PATH || "/project-requirement-scope-options";
const uiPath = process.env.PM_UI_PATH || "/workspace/quality-management";
const timeoutMs = Number(process.env.PM_API_TIMEOUT_MS || 30_000);
const persistenceDelayMs = Number(process.env.PM_API_PERSISTENCE_DELAY_MS || 350);
let workspaceId = String(process.env.PM_API_WORKSPACE_ID ?? "").trim();

function configuredPath() {
  if (!process.env.PM_API_REQUIREMENT_PATH) return null;
  try {
    return JSON.parse(process.env.PM_API_REQUIREMENT_PATH);
  } catch {
    throw new Error("PM_API_REQUIREMENT_PATH must be a JSON array of three names");
  }
}

const severityLabels = { p0: "致命（P0）", p1: "严重（P1）", p2: "一般（P2）", p3: "轻微（P3）" };
const priorityLabels = { urgent: "紧急", high: "高", medium: "中", low: "低" };

function fail(message, code = 1) {
  process.stderr.write(`${JSON.stringify({ ok: false, error: message })}\n`);
  process.exit(code);
}

function usage() {
  process.stderr.write("Usage: pm-submit-api.mjs [--dry-run] <bug.json>\n");
  process.stderr.write("       pm-submit-api.mjs [--dry-run] --json-base64 <base64-json>\n");
  process.exit(64);
}

function normalizeTitle(value) {
  return `【Codex自动化】${String(value || "").replace(/^(【Codex自动化】)+/, "")}`;
}

function normalizeNumberedLines(value) {
  let text = String(value || "").replace(/\r\n?/g, "\n").trim();
  const numberedMarker = /(?:^|[^\S\n]+)(\d{1,2})([.、．)）])[^\S\n]*/gm;
  if ([...text.matchAll(numberedMarker)].length < 2) return text;
  text = text.replace(numberedMarker, (match, number, punctuation, offset) => {
    const prefix = offset === 0 || text[offset - 1] === "\n" ? "" : "\n";
    return `${prefix}${number}${punctuation} `;
  });
  return text.replace(/[ \t]+$/gm, "").trim();
}

function independentResultValue(sectionTitle, detailedValue) {
  const lines = String(detailedValue || "")
    .replace(/\r\n?/g, "\n")
    .split("\n")
    .map(line => line.trim())
    .filter(Boolean);
  if (lines.length <= 1) return lines[0] || "";
  return `详见上方“复现步骤”中的${sectionTitle}竖列明细。`;
}

async function readSpec({ file, jsonBase64 }) {
  if (!file && !jsonBase64) usage();
  let spec;
  try {
    const raw = jsonBase64
      ? Buffer.from(jsonBase64, "base64").toString("utf8")
      : await fs.readFile(file, "utf8");
    spec = JSON.parse(raw);
  } catch (error) {
    throw new Error(`cannot read BUG spec: ${error.message}`);
  }
  if (!spec || typeof spec !== "object" || Array.isArray(spec)) throw new Error("BUG spec must be a JSON object");
  const path = spec.requirement_path === undefined ? configuredPath() : spec.requirement_path;
  if (!Array.isArray(path) || path.length !== 3 || !path.every(name => typeof name === "string" && name.trim())) {
    throw new Error("Set requirement_path or PM_API_REQUIREMENT_PATH to [project set, project, requirement]");
  }
  const actualResultDetails = normalizeNumberedLines(spec.actual_result);
  const expectedResultDetails = normalizeNumberedLines(spec.expected_result);
  const normalized = {
    ...spec,
    title: normalizeTitle(spec.title),
    project_set: path[0] || "",
    project: path[1] || "",
    requirement: path[2] || "",
    found_environment: spec.found_environment || "test",
    severity_key: spec.severity_key || "",
    priority_key: spec.priority_key || "",
    steps: normalizeNumberedLines(spec.steps),
    actual_result_details: actualResultDetails,
    expected_result_details: expectedResultDetails,
    actual_result: independentResultValue("[实际结果]", actualResultDetails),
    expected_result: independentResultValue("[预期结果]", expectedResultDetails),
  };
  if (!normalized.title || normalized.title === "【Codex自动化】") throw new Error("title is required");
  for (const [key, label] of [["steps", "steps"], ["actual_result_details", "actual_result"], ["expected_result_details", "expected_result"]]) {
    if (!normalized[key]) throw new Error(`${label} is required`);
  }
  if (!normalized.project_set || !normalized.project || !normalized.requirement) {
    throw new Error("requirement_path must contain project set, project, and requirement");
  }
  if (!Object.hasOwn(severityLabels, normalized.severity_key)) throw new Error("severity_key must be p0, p1, p2, or p3");
  if (!Object.hasOwn(priorityLabels, normalized.priority_key)) throw new Error("priority_key must be urgent, high, medium, or low");
  if (normalized.screenshot_path && !existsSync(normalized.screenshot_path)) throw new Error(`Screenshot not found: ${normalized.screenshot_path}`);
  return normalized;
}

function pathUrl(path, query, base = apiBaseUrl) {
  const url = new URL(path.replace(/^\//, ""), `${base}/`);
  for (const [key, value] of Object.entries(query || {})) {
    if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, value);
  }
  return url.toString();
}

function authHeaders() {
  const headers = { Accept: "application/json" };
  if (process.env.PM_API_AUTH_HEADER) {
    const separator = process.env.PM_API_AUTH_HEADER.indexOf(":");
    if (separator < 1) throw new Error("PM_API_AUTH_HEADER must use 'Name: value' format");
    headers[process.env.PM_API_AUTH_HEADER.slice(0, separator).trim()] = process.env.PM_API_AUTH_HEADER.slice(separator + 1).trim();
  } else if (process.env.PM_API_TOKEN) {
    headers.Authorization = `Bearer ${process.env.PM_API_TOKEN}`;
  } else if (process.env.PM_API_ALLOW_ANONYMOUS !== "1") {
    throw new Error("API authentication is not configured; set PM_API_TOKEN or PM_API_AUTH_HEADER");
  }
  if (workspaceId) headers["X-Workspace-ID"] = workspaceId;
  headers["X-Timezone"] = process.env.PM_API_TIMEZONE || "Asia/Shanghai";
  return headers;
}

async function resolveWorkspaceId() {
  if (workspaceId) return workspaceId;
  const url = pathUrl("/api/v1/core/workspaces", undefined, siteUrl);
  const headers = authHeaders();
  delete headers["X-Workspace-ID"];
  const response = await fetch(url, { headers, signal: AbortSignal.timeout(timeoutMs) });
  const decoded = decodeResponse({ status: response.status, body: await response.text() }, url);
  const candidates = collectRecords(decoded).filter(record => Number(record?.id) > 0 && record?.enabled !== false);
  const defaults = candidates.filter(record => record?.is_default === true);
  const selected = defaults.length === 1 ? defaults[0] : candidates.length === 1 ? candidates[0] : null;
  if (!selected) throw new Error("Workspace did not resolve uniquely; set PM_API_WORKSPACE_ID");
  workspaceId = String(selected.id);
  return workspaceId;
}

async function request(method, path, { query, body, form } = {}) {
  const url = pathUrl(path, query);
  const headers = authHeaders();
  if (form) {
    const formEntries = form.map(({ name, value, fileName, type }) => ({ name, value, fileName, type }));
    const multipart = new FormData();
    for (const entry of formEntries) {
      if (entry.fileName) multipart.append(entry.name, new Blob([Buffer.from(entry.value, "base64")], { type: entry.type || "application/octet-stream" }), entry.fileName);
      else multipart.append(entry.name, entry.value);
    }
    const response = await fetch(url, { method, headers, body: multipart, signal: AbortSignal.timeout(timeoutMs) });
    return decodeResponse({ status: response.status, body: await response.text() }, url);
  }
  const payload = body === undefined ? undefined : JSON.stringify(body);
  if (payload) headers["Content-Type"] = "application/json";
  const response = await fetch(url, { method, headers, body: payload, signal: AbortSignal.timeout(timeoutMs) });
  return decodeResponse({ status: response.status, body: await response.text() }, url);
}

function decodeResponse(result, url) {
  const status = Number(result?.status || 0);
  let body = null;
  if (result?.body) {
    try {
      body = JSON.parse(result.body);
    } catch {
      body = result.body;
    }
  }
  if (status < 200 || status >= 300) {
    const detail = body?.message || body?.error || (body && typeof body === "object" ? JSON.stringify(body) : result?.body) || `HTTP ${status}`;
    throw new Error(`PM项目管理平台 API ${status}: ${detail}`);
  }
  return body;
}

function collectRecords(value) {
  if (!value) return [];
  if (Array.isArray(value)) return value.flatMap(collectRecords);
  if (typeof value !== "object") return [];
  for (const key of ["items", "records", "list", "data", "results", "bugs", "requirements"]) {
    if (value[key] !== undefined && value[key] !== null) return collectRecords(value[key]);
  }
  return [value];
}

function recordId(record) {
  return record?.id ?? record?.bug_id ?? record?.bugId ?? record?.requirement_id ?? record?.requirementId ?? record?.number;
}

function recordTitle(record) {
  return String(record?.title ?? record?.name ?? "").trim();
}

function extractId(value) {
  if (!value || typeof value !== "object") return "";
  return String(value.id ?? value.bug_id ?? value.bugId ?? value.data?.id ?? value.data?.bug_id ?? value.data?.bugId ?? "");
}

function paragraph(text = "") {
  return text ? { type: "paragraph", content: [{ type: "text", text }] } : { type: "paragraph" };
}

function sectionNodes(title, value) {
  const lines = String(value || "").replace(/\r\n?/g, "\n").split("\n").map(line => line.trim()).filter(Boolean);
  return [paragraph(title), ...lines.map(line => paragraph(line)), paragraph()];
}

function reproductionText(spec, inlineImageUrl) {
  const content = [
    ...sectionNodes("[步骤]", spec.steps),
    ...sectionNodes("[实际结果]", spec.actual_result_details),
    ...sectionNodes("[预期结果]", spec.expected_result_details),
  ];
  if (inlineImageUrl) {
    content.push(
      paragraph("证据截图"),
      {
        type: "image",
        attrs: {
          src: String(inlineImageUrl),
          alt: "证据截图",
          title: null,
          width: null,
          height: null,
        },
      },
      paragraph(),
    );
  }
  return JSON.stringify({ type: "doc", content });
}

function parseReproduction(value) {
  let document;
  try {
    document = JSON.parse(String(value || ""));
  } catch {
    throw new Error("Saved reproduction is not valid TipTap JSON");
  }
  if (document?.type !== "doc" || !Array.isArray(document.content)) {
    throw new Error("Saved reproduction is not a TipTap document");
  }
  return document;
}

function reproductionParagraphs(document) {
  return document.content
    .filter(node => node?.type === "paragraph")
    .map(node => Array.isArray(node.content) ? node.content.map(part => part?.text || "").join("") : "");
}

function verifyReproduction(savedValue, spec, inlineImageUrl) {
  const document = parseReproduction(savedValue);
  const paragraphs = reproductionParagraphs(document);
  const expectedParagraphs = [
    "[步骤]",
    ...spec.steps.split("\n"),
    "",
    "[实际结果]",
    ...spec.actual_result_details.split("\n"),
    "",
    "[预期结果]",
    ...spec.expected_result_details.split("\n"),
    "",
  ];
  if (inlineImageUrl) expectedParagraphs.push("证据截图", "");
  if (JSON.stringify(paragraphs) !== JSON.stringify(expectedParagraphs)) {
    throw new Error("Saved reproduction paragraph order or vertical line layout mismatch");
  }
  if (inlineImageUrl) {
    const images = document.content.filter(node => node?.type === "image");
    if (images.length !== 1 || images[0]?.attrs?.src !== inlineImageUrl) {
      throw new Error("Saved reproduction screenshot node mismatch");
    }
  }
}

async function duplicateCheck(spec) {
  const response = await request("GET", listPath, { query: { q: spec.title, limit: 20, offset: 0 } });
  const exact = collectRecords(response).filter(record => recordTitle(record) === spec.title);
  if (exact.length) {
    const id = recordId(exact[0]);
    throw new Error(`Duplicate BUG title already exists: ${spec.title}${id ? ` (${id})` : ""}`);
  }
  return { checked: true, candidates: collectRecords(response).length };
}

async function resolveRequirement(spec) {
  if (spec.requirement_id) return String(spec.requirement_id);
  if (process.env.PM_API_REQUIREMENT_ID) {
    const configured = configuredPath();
    const requested = [spec.project_set, spec.project, spec.requirement];
    if (Array.isArray(configured) && configured.length === 3 && requested.every((v, i) => v === configured[i])) {
      return process.env.PM_API_REQUIREMENT_ID;
    }
  }
  let response;
  try {
    response = await request("GET", requirementLookupPath, { query: { project_set: spec.project_set, project: spec.project, title: spec.requirement, search: spec.requirement } });
  } catch (error) {
    throw new Error(`Requirement lookup failed; provide requirement_id or configure PM_API_REQUIREMENT_LOOKUP_PATH: ${error.message}`);
  }
  const scope = response?.data || response;
  const projectSets = Array.isArray(scope?.project_sets) ? scope.project_sets : [];
  const projects = Array.isArray(scope?.projects) ? scope.projects : [];
  const requirements = Array.isArray(scope?.requirements) ? scope.requirements : [];
  const matchingProjectSets = projectSets.filter(record => recordTitle(record) === spec.project_set);
  const projectSetIds = new Set(matchingProjectSets.map(recordId).filter(Boolean).map(String));
  const matchingProjects = projects.filter(record =>
    recordTitle(record) === spec.project && projectSetIds.has(String(record.project_new_id ?? record.project_set_id ?? record.parent_id ?? ""))
  );
  const projectIds = new Set(matchingProjects.map(recordId).filter(Boolean).map(String));
  const candidates = requirements.filter(record =>
    recordTitle(record) === spec.requirement &&
    projectSetIds.has(String(record.project_new_id ?? record.project_set_id ?? "")) &&
    projectIds.has(String(record.version_task_new_id ?? record.project_id ?? record.parent_id ?? ""))
  );
  if (candidates.length === 0) throw new Error(`Requirement did not resolve: ${spec.project_set} / ${spec.project} / ${spec.requirement}`);
  if (candidates.length !== 1) throw new Error(`Requirement must resolve to exactly one candidate: ${spec.project_set} / ${spec.project} / ${spec.requirement} (found ${candidates.length})`);
  const id = recordId(candidates[0]);
  if (!id) throw new Error("Requirement API response did not contain an id");
  return String(id);
}

function buildPayload(spec, requirementId, inlineImageUrl = null) {
  const text = reproductionText(spec, inlineImageUrl);
  const numericRequirementId = Number(requirementId);
  return {
    title: spec.title,
    ...(requirementId ? { requirement_id: Number.isSafeInteger(numericRequirementId) && numericRequirementId > 0 ? numericRequirementId : requirementId } : {}),
    status: spec.status || "triage",
    bug_type: spec.bug_type || "code_error",
    defect_domain: spec.defect_domain || "functional",
    severity_key: spec.severity_key,
    priority_key: spec.priority_key,
    priority: spec.priority_key,
    due_date: spec.due_date ?? null,
    found_environment: spec.found_environment,
    operating_system: spec.operating_system || "",
    browser: spec.browser || "",
    assignee_user_id: spec.assignee_user_id ?? null,
    reviewer_user_id: spec.reviewer_user_id ?? null,
    resolution_reason: spec.resolution_reason || "",
    resolution_note: spec.resolution_note || "",
    reproduction_steps: text,
    reproduction_materials: inlineImageUrl ? [{ url: inlineImageUrl }] : [],
    actual_result: spec.actual_result,
    expected_result: spec.expected_result,
    source_execution_id: spec.source_execution_id ?? null,
    source_test_id: spec.source_test_id ?? null,
  };
}

async function uploadScreenshot(spec, requirementId) {
  if (!spec.screenshot_path) return null;
  if (!requirementId) throw new Error("Screenshot upload requires requirement_id");
  const bytes = await fs.readFile(spec.screenshot_path);
  const fileName = spec.screenshot_path.split(/[\\/]/).pop() || "evidence.png";
  const extension = fileName.split(".").pop()?.toLowerCase();
  const mimeType = ({ jpg: "image/jpeg", jpeg: "image/jpeg", gif: "image/gif", webp: "image/webp" })[extension] || "image/png";
  const result = await request("POST", uploadPath, { form: [
    { name: "file", value: Buffer.from(bytes).toString("base64"), fileName, type: mimeType },
    { name: "requirement_id", value: String(requirementId) },
  ] });
  const url = result?.url || result?.data?.url || result?.material_url || result?.data?.material_url || result?.data?.material?.url || result?.material?.url;
  if (!url) throw new Error("Screenshot upload response did not contain a material URL");
  return url;
}

async function main() {
  if (!siteUrl) throw new Error("Configure PM_BASE_URL before using the submitter");
  const started = performance.now();
  const args = process.argv.slice(2);
  let dryRun = false;
  let file = "";
  let jsonBase64 = "";
  for (let index = 0; index < args.length; index += 1) {
    const argument = args[index];
    if (argument === "--dry-run") {
      dryRun = true;
    } else if (argument === "--json-base64") {
      index += 1;
      if (index >= args.length || jsonBase64 || file) usage();
      jsonBase64 = args[index];
    } else if (!file && !jsonBase64) {
      file = argument;
    } else {
      usage();
    }
  }
  if ((!file && !jsonBase64) || (file && jsonBase64)) usage();
  const spec = await readSpec({ file, jsonBase64 });
  await resolveWorkspaceId();
  const [duplicate, requirementId] = await Promise.all([
    duplicateCheck(spec),
    resolveRequirement(spec),
  ]);
  let inlineImageUrl = null;
  const payload = buildPayload(spec, requirementId);
  if (dryRun) {
    process.stdout.write(`${JSON.stringify({ ok: true, dry_run: true, transport: "api", input_mode: jsonBase64 ? "inline_base64" : "file", duplicate_check: duplicate, requirement_id: requirementId, would_upload_screenshot: Boolean(spec.screenshot_path), request: { method: "POST", path: createPath, payload } })}\n`);
    return;
  }
  inlineImageUrl = await uploadScreenshot(spec, requirementId);
  const createStarted = performance.now();
  const created = await request("POST", createPath, { body: buildPayload(spec, requirementId, inlineImageUrl) });
  const createDurationMs = Math.round(performance.now() - createStarted);
  const bugId = extractId(created);
  if (!bugId) throw new Error("Create API response did not contain a BUG id");
  const verificationStarted = performance.now();
  if (persistenceDelayMs > 0) await new Promise(resolve => setTimeout(resolve, persistenceDelayMs));
  const [detail, listResult] = await Promise.all([
    request("GET", detailPath.replace("{id}", encodeURIComponent(bugId))),
    request("GET", listPath, { query: { q: spec.title, limit: 20, offset: 0 } }),
  ]);
  const saved = detail?.data || detail;
  const savedTitle = recordTitle(saved);
  if (savedTitle !== spec.title) throw new Error(`Saved BUG title mismatch: ${savedTitle || "missing"}`);
  const savedEnvironment = saved?.found_environment ?? saved?.foundEnvironment ?? saved?.environment;
  if (savedEnvironment !== spec.found_environment) throw new Error(`Saved environment mismatch: ${savedEnvironment ?? "missing"}`);
  const savedRequirementId = saved?.requirement_id ?? saved?.requirementId ?? saved?.requirement?.id;
  if (String(savedRequirementId ?? "") !== String(requirementId)) throw new Error(`Saved requirement mismatch: ${savedRequirementId ?? "missing"}`);
  const savedSeverity = saved?.severity_key ?? saved?.severityKey ?? saved?.severity?.key ?? saved?.severity;
  if (![spec.severity_key, severityLabels[spec.severity_key]].includes(savedSeverity)) throw new Error(`Saved severity mismatch: ${savedSeverity ?? "missing"}`);
  const savedPriority = saved?.priority_key ?? saved?.priorityKey ?? saved?.priority?.key ?? saved?.priority;
  if (![spec.priority_key, priorityLabels[spec.priority_key]].includes(savedPriority)) throw new Error(`Saved priority mismatch: ${savedPriority ?? "missing"}`);
  const savedReproduction = saved?.reproduction_steps ?? saved?.reproductionSteps ?? saved?.steps ?? "";
  verifyReproduction(savedReproduction, spec, inlineImageUrl);
  const savedActualResult = String(saved?.actual_result ?? saved?.actualResult ?? "");
  if (savedActualResult !== spec.actual_result) throw new Error(`Saved actual result mismatch: ${savedActualResult || "missing"}`);
  const savedExpectedResult = String(saved?.expected_result ?? saved?.expectedResult ?? "");
  if (savedExpectedResult !== spec.expected_result) throw new Error(`Saved expected result mismatch: ${savedExpectedResult || "missing"}`);
  if (inlineImageUrl && !JSON.stringify(saved).includes(inlineImageUrl)) throw new Error("Saved detail does not contain the inline screenshot URL");
  const persistedRows = collectRecords(listResult).filter(record => recordTitle(record) === spec.title);
  const persisted = persistedRows.some(record => String(recordId(record) ?? "") === String(bugId));
  if (!persisted) throw new Error(`Created BUG was not persisted in the exact-title list: ${spec.title} (${bugId})`);
  const verificationDurationMs = Math.round(performance.now() - verificationStarted);
  const uiUrl = new URL(`${uiPath.replace(/\/$/, "")}/bugs/${encodeURIComponent(bugId)}`, `${siteUrl}/`);
  process.stdout.write(`${JSON.stringify({ ok: true, transport: "api", input_mode: jsonBase64 ? "inline_base64" : "file", persisted: true, bug_number: String(created.bug_number || created.number || saved.bug_number || saved.number || `BUG-${bugId}`), bug_id: bugId, title: spec.title, url: uiUrl.toString(), requirement: [spec.project_set, spec.project, spec.requirement].join(" / "), requirement_id: requirementId, severity: severityLabels[spec.severity_key], priority: priorityLabels[spec.priority_key], found_environment: spec.found_environment, inline_image_url: inlineImageUrl, create_duration_ms: createDurationMs, verification_duration_ms: verificationDurationMs, duration_ms: Math.round(performance.now() - started) })}\n`);
}

main().catch(error => fail(error.message));
