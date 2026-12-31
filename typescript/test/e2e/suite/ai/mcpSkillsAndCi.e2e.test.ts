import * as assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import * as fs from 'node:fs';
import * as http from 'node:http';
import * as os from 'node:os';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { activateAndWaitForReady, getE2eEnv, waitFor } from '../_helpers';

function postJsonRpc(
    endpointUrl: string,
    payload: Record<string, unknown>,
    bearerToken?: string,
    sessionId?: string,
): Promise<{ status: number; headers: http.IncomingHttpHeaders; body: Record<string, unknown> | null }> {
    return new Promise((resolve, reject) => {
        const urlObj = new URL(endpointUrl);
        const raw = JSON.stringify(payload);
        const headers: Record<string, string | number> = {
            'Content-Type': 'application/json',
            Accept: 'application/json',
            'Content-Length': Buffer.byteLength(raw),
        };
        if (bearerToken) {
            headers.Authorization = `Bearer ${bearerToken}`;
        }
        if (sessionId) {
            headers['Mcp-Session-Id'] = sessionId;
        }
        const req = http.request(
            {
                hostname: urlObj.hostname,
                port: urlObj.port,
                path: urlObj.pathname + urlObj.search,
                method: 'POST',
                headers,
                timeout: 15_000,
            },
            (res) => {
                const chunks: Buffer[] = [];
                res.on('data', (c) => chunks.push(Buffer.from(c)));
                res.on('end', () => {
                    const text = Buffer.concat(chunks).toString('utf-8').trim();
                    let parsed: Record<string, unknown> | null = null;
                    if (text) {
                        try {
                            parsed = JSON.parse(text) as Record<string, unknown>;
                        } catch {
                            parsed = { raw: text };
                        }
                    }
                    resolve({ status: res.statusCode ?? 0, headers: res.headers, body: parsed });
                });
            },
        );
        req.on('error', reject);
        req.on('timeout', () => req.destroy(new Error(`Timed out POST ${endpointUrl}`)));
        req.write(raw);
        req.end();
    });
}

suite('AI, MCP & CI - Embedded HTTP MCP Server, MCP stdio Launcher, Skills & Headless CI', () => {
    const env = getE2eEnv();

    suiteSetup(async () => {
        await activateAndWaitForReady();
    });

    test('serves authenticated Streamable HTTP MCP requests (tools, resources, prompts) and rejects unauthorized callers', async () => {
        const api = await activateAndWaitForReady();
        const endpoint = await waitFor('embedded MCP endpoint ready', () => api.getMcpEndpoint(), 30_000, 300);
        assert.ok(endpoint.url.startsWith('http://127.0.0.1:'));
        assert.ok(endpoint.token.length >= 16);

        // 1. Unauthorized caller MUST be rejected with 401
        const unauth = await postJsonRpc(endpoint.url, {
            jsonrpc: '2.0',
            id: 1,
            method: 'initialize',
            params: { protocolVersion: '2025-03-26', capabilities: {}, clientInfo: { name: 'e2e', version: '1.0' } },
        });
        assert.equal(unauth.status, 401, 'MCP HTTP endpoint must reject requests without Bearer token');

        // 2. Authorized initialize
        const initRes = await postJsonRpc(
            endpoint.url,
            {
                jsonrpc: '2.0',
                id: 2,
                method: 'initialize',
                params: {
                    protocolVersion: '2025-03-26',
                    capabilities: {},
                    clientInfo: { name: 'e2e', version: '1.0' },
                },
            },
            endpoint.token,
        );
        assert.equal(initRes.status, 200);
        const sessionId =
            typeof initRes.headers['mcp-session-id'] === 'string' ? initRes.headers['mcp-session-id'] : undefined;

        // 3. tools/list
        const toolsRes = await postJsonRpc(
            endpoint.url,
            { jsonrpc: '2.0', id: 3, method: 'tools/list', params: {} },
            endpoint.token,
            sessionId,
        );
        assert.equal(toolsRes.status, 200);
        const tools = ((toolsRes.body?.result as { tools?: Array<{ name: string }> })?.tools ?? []).map((t) => t.name);
        for (const expected of [
            'get_effective_doctype',
            'trace_doctype_hooks',
            'resolve_frappe_symbol',
            'search_whitelisted_apis',
            'find_doctype_references',
            'find_field_usages',
            'explain_permission_chain',
            'validate_frappe_file',
        ]) {
            assert.ok(tools.includes(expected), `Missing MCP tool ${expected} in ${JSON.stringify(tools)}`);
        }

        // 4. tools/call on real User + E2E Demo Item
        const dtCall = await postJsonRpc(
            endpoint.url,
            {
                jsonrpc: '2.0',
                id: 4,
                method: 'tools/call',
                params: { name: 'get_effective_doctype', arguments: { doctype: 'E2E Demo Item' } },
            },
            endpoint.token,
            sessionId,
        );
        assert.equal(dtCall.status, 200);
        const dtText = JSON.stringify(dtCall.body?.result ?? {});
        assert.ok(
            dtText.includes('custom_priority'),
            `Expected custom_priority in MCP get_effective_doctype: ${dtText}`,
        );

        const hooksCall = await postJsonRpc(
            endpoint.url,
            {
                jsonrpc: '2.0',
                id: 5,
                method: 'tools/call',
                params: { name: 'trace_doctype_hooks', arguments: { doctype: 'E2E Demo Item' } },
            },
            endpoint.token,
            sessionId,
        );
        assert.equal(hooksCall.status, 200);
        assert.ok(JSON.stringify(hooksCall.body?.result ?? {}).includes('validate_item'));

        const apisCall = await postJsonRpc(
            endpoint.url,
            {
                jsonrpc: '2.0',
                id: 6,
                method: 'tools/call',
                params: { name: 'search_whitelisted_apis', arguments: { query: 'public_ping' } },
            },
            endpoint.token,
            sessionId,
        );
        assert.equal(apisCall.status, 200);
        assert.ok(JSON.stringify(apisCall.body?.result ?? {}).includes('e2e_demo.api.public_ping'));

        // 5. resources/list & prompts/list
        const resList = await postJsonRpc(
            endpoint.url,
            { jsonrpc: '2.0', id: 7, method: 'resources/list', params: {} },
            endpoint.token,
            sessionId,
        );
        assert.equal(resList.status, 200);
        const resources = (resList.body?.result as { resources?: unknown[] })?.resources ?? [];
        assert.ok(resources.length >= 3, `Expected >= 3 MCP resources, got ${resources.length}`);

        const promptsList = await postJsonRpc(
            endpoint.url,
            { jsonrpc: '2.0', id: 8, method: 'prompts/list', params: {} },
            endpoint.token,
            sessionId,
        );
        assert.equal(promptsList.status, 200);
        const prompts = (promptsList.body?.result as { prompts?: unknown[] })?.prompts ?? [];
        assert.ok(prompts.length >= 3, `Expected >= 3 MCP prompts, got ${prompts.length}`);
    });

    test('launches generated MCP stdio shim and completes real JSON-RPC handshake + tool call', async () => {
        const api = await activateAndWaitForReady();
        const launcher = path.join(api.getStorageDir(), 'launch_mcp_stdio.py');
        assert.ok(fs.existsSync(launcher), `Expected generated MCP stdio launcher at ${launcher}`);

        const inputLines =
            [
                JSON.stringify({
                    jsonrpc: '2.0',
                    id: 1,
                    method: 'initialize',
                    params: {
                        protocolVersion: '2025-03-26',
                        capabilities: {},
                        clientInfo: { name: 'e2e', version: '1' },
                    },
                }),
                JSON.stringify({
                    jsonrpc: '2.0',
                    id: 2,
                    method: 'tools/call',
                    params: { name: 'get_effective_doctype', arguments: { doctype: 'User' } },
                }),
            ].join('\n') + '\n';

        const proc = spawnSync(
            env.pythonExe,
            [launcher, '--bench', env.benchDir, '--storage-dir', api.getStorageDir()],
            {
                input: inputLines,
                encoding: 'utf-8',
                timeout: 45_000,
            },
        );
        assert.equal(proc.status, 0, `mcp_stdio failed (stderr: ${proc.stderr})`);
        const responses = proc.stdout
            .trim()
            .split(/\r?\n/)
            .filter(Boolean)
            .map((line) => JSON.parse(line) as { id?: number; result?: unknown });
        assert.ok(responses.some((r) => r.id === 1 && Boolean(r.result)));
        assert.ok(
            responses.some((r) => r.id === 2 && JSON.stringify(r.result).includes('email')),
            `Expected real User schema from mcp_stdio: ${proc.stdout.slice(0, 500)}`,
        );
    });

    test('runs headless CI validator (python/validate_ci.py) against real e2e_demo app and emits NDJSON', async function () {
        this.timeout(180_000);
        const ext = vscode.extensions.getExtension('saivineeth.frappe-vscode');
        const extRoot = ext ? ext.extensionPath : env.repoRoot;
        const validateCiScript = path.join(extRoot, 'python', 'validate_ci.py');
        const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-e2e-ci-'));
        const settingsPath = path.join(tmpDir, 'settings.json');
        fs.writeFileSync(settingsPath, '{}\n', 'utf-8');

        try {
            const proc = await new Promise<{ status: number | null; stdout: string; stderr: string }>(
                (resolve, reject) => {
                    const child = spawn(
                        env.pythonExe,
                        [
                            validateCiScript,
                            '--workspace',
                            path.join(env.benchDir, 'apps', 'e2e_demo'),
                            '--settings',
                            settingsPath,
                        ],
                        {
                            cwd: extRoot,
                            env: {
                                ...process.env,
                                PYTHONPATH: `${path.join(extRoot, 'python')}${path.delimiter}${path.join(extRoot, 'bundled', 'libs')}`,
                            },
                        },
                    );
                    let stdout = '';
                    let stderr = '';
                    const timer = setTimeout(() => {
                        child.kill('SIGKILL');
                        reject(new Error(`validate_ci.py timed out after 170s (stderr: ${stderr.slice(0, 400)})`));
                    }, 170_000);
                    child.stdout.on('data', (chunk: Buffer) => {
                        stdout += chunk.toString('utf-8');
                    });
                    child.stderr.on('data', (chunk: Buffer) => {
                        stderr += chunk.toString('utf-8');
                    });
                    child.on('error', (err) => {
                        clearTimeout(timer);
                        reject(err);
                    });
                    child.on('close', (code) => {
                        clearTimeout(timer);
                        resolve({ status: code, stdout, stderr });
                    });
                },
            );
            assert.ok(
                proc.status === 0 || proc.status === 1,
                `Expected validate_ci.py exit code 0 or 1, got ${proc.status} (stderr: ${proc.stderr})`,
            );
            const lines = proc.stdout
                .trim()
                .split(/\r?\n/)
                .filter(Boolean)
                .map((line) => JSON.parse(line) as { type?: string; status?: string; eligible?: number });
            assert.ok(lines.length >= 1, `Expected NDJSON output from validate_ci.py, got: ${proc.stdout}`);
            const terminal = lines.find((entry) => entry.type === 'terminal');
            assert.ok(
                terminal,
                `Expected terminal record in validate_ci.py NDJSON output: ${proc.stdout.slice(0, 400)}`,
            );
            assert.equal(terminal.status, 'complete');
            assert.ok(
                (terminal.eligible ?? 0) >= 1,
                `Expected >= 1 eligible source in e2e_demo: ${JSON.stringify(terminal)}`,
            );
        } finally {
            fs.rmSync(tmpDir, { recursive: true, force: true });
        }
    });
});
