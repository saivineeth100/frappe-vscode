import React, { useMemo, useState } from 'react';
import {
    MAX_REQUEST_BODY_BYTES,
    type EndpointPreparedData,
    type EndpointResponseData,
    type PreparedEndpointTicket,
} from '../../../src/views/site_workbench/protocol';
import { formatBytes, PillBadge, PillTone, SectionCard, StatusBadge, TierMarker } from '../../shared/UiPrimitives';

export interface PrepareEndpointParams {
    readonly origin: string;
    readonly dottedEndpoint: string;
    readonly verb: 'POST' | 'GET';
    readonly body: string;
}

function formatPrettyBody(raw: string): string {
    if (!raw) {
        return '(empty body)';
    }
    try {
        return JSON.stringify(JSON.parse(raw), null, 2);
    } catch {
        return raw;
    }
}

export function EndpointWorkbenchTab({
    initialOrigin,
    initialEndpoint,
    preparedTicket,
    preparedError,
    endpointResponse,
    onInvalidateTicket,
    onPrepareEndpoint,
    onSendEndpoint,
}: {
    initialOrigin: string;
    initialEndpoint: string;
    preparedTicket?: PreparedEndpointTicket;
    preparedError?: EndpointPreparedData;
    endpointResponse?: EndpointResponseData;
    onInvalidateTicket?: () => void;
    onPrepareEndpoint: (params: PrepareEndpointParams) => void;
    onSendEndpoint: (ticket: PreparedEndpointTicket, authHeader?: string) => void;
}) {
    const [origin, setOrigin] = useState(initialOrigin);
    const [verb, setVerb] = useState<'POST' | 'GET'>('POST');
    const [dottedEndpoint, setDottedEndpoint] = useState(initialEndpoint);
    const [authHeader, setAuthHeader] = useState('');
    const [body, setBody] = useState('{}');

    const bodyBytes = useMemo(() => new TextEncoder().encode(body).length, [body]);
    const bodyTooLarge = bodyBytes > MAX_REQUEST_BODY_BYTES;

    const invalidateAnd = (setter: () => void) => {
        setter();
        onInvalidateTicket?.();
    };

    const headerEntries = useMemo(
        () => Object.entries(endpointResponse?.redactedResponseHeaders ?? {}),
        [endpointResponse],
    );

    return (
        <div className="fb-stack">
            <form
                className="fb-form"
                onSubmit={(e) => {
                    e.preventDefault();
                    if (!bodyTooLarge && origin.trim() && dottedEndpoint.trim()) {
                        onPrepareEndpoint({
                            origin: origin.trim(),
                            dottedEndpoint: dottedEndpoint.trim(),
                            verb,
                            body,
                        });
                    }
                }}
            >
                <div className="fb-form-grid">
                    <div className="fb-field">
                        <label htmlFor="ep-origin">Origin</label>
                        <input
                            id="ep-origin"
                            className="fb-input"
                            type="text"
                            value={origin}
                            onChange={(e) => invalidateAnd(() => setOrigin(e.target.value))}
                            placeholder="http://localhost:8000"
                        />
                    </div>
                    <div className="fb-field">
                        <label htmlFor="ep-verb">HTTP Method</label>
                        <select
                            id="ep-verb"
                            className="fb-select"
                            value={verb}
                            onChange={(e) => invalidateAnd(() => setVerb(e.target.value === 'GET' ? 'GET' : 'POST'))}
                        >
                            <option value="POST">POST</option>
                            <option value="GET">GET</option>
                        </select>
                    </div>
                </div>

                <div className="fb-field">
                    <label htmlFor="ep-path">Whitelisted Dotted Endpoint</label>
                    <input
                        id="ep-path"
                        className="fb-input fb-mono"
                        type="text"
                        value={dottedEndpoint}
                        onChange={(e) => invalidateAnd(() => setDottedEndpoint(e.target.value))}
                        placeholder="my_app.api.get_summary"
                    />
                </div>

                <div className="fb-field">
                    <label htmlFor="ep-auth">Authorization Header (Optional · Request-Local · Never Persisted)</label>
                    <input
                        id="ep-auth"
                        className="fb-input fb-mono"
                        type="password"
                        value={authHeader}
                        onChange={(e) => setAuthHeader(e.target.value)}
                        placeholder="token api_key:api_secret"
                        autoComplete="off"
                    />
                </div>

                {verb === 'POST' ? (
                    <div className="fb-field">
                        <div className="fb-space-between">
                            <label htmlFor="ep-body">JSON Request Body</label>
                            <span className={`fb-wb-byte-meter ${bodyTooLarge ? 'fb-wb-byte-meter-over' : ''}`}>
                                {formatBytes(bodyBytes)} / {formatBytes(MAX_REQUEST_BODY_BYTES)}
                            </span>
                        </div>
                        <textarea
                            id="ep-body"
                            className={`fb-textarea ${bodyTooLarge ? 'fb-input-error' : ''}`}
                            value={body}
                            onChange={(e) => invalidateAnd(() => setBody(e.target.value))}
                        />
                    </div>
                ) : null}

                <div className="fb-space-between">
                    <div className="fb-row">
                        <button
                            id="btn-prepare"
                            type="submit"
                            className="fb-btn fb-btn-secondary"
                            disabled={bodyTooLarge || !origin.trim() || !dottedEndpoint.trim()}
                        >
                            1. Prepare Request Preview
                        </button>
                        <button
                            id="btn-send"
                            type="button"
                            className="fb-btn"
                            disabled={!preparedTicket}
                            onClick={() => {
                                if (preparedTicket) {
                                    onSendEndpoint(preparedTicket, authHeader.trim() || undefined);
                                }
                            }}
                        >
                            <span>2. Send Confirmed Request</span>
                            <TierMarker tier={2} />
                        </button>
                    </div>
                    <span className="fb-muted">Single-use ticket · Redirects blocked · Secrets redacted</span>
                </div>
            </form>

            {preparedError?.error ? (
                <div className="fb-banner fb-banner-error" role="alert">
                    <span>{preparedError.error}</span>
                </div>
            ) : null}

            {preparedTicket ? (
                <div className="fb-wb-preview-card" role="status">
                    <div className="fb-space-between">
                        <div className="fb-row">
                            <StatusBadge status="active" label="Prepared · Single-Use Ready" />
                            <PillBadge tone={PillTone.Accent}>{preparedTicket.method}</PillBadge>
                        </div>
                        <span className="fb-muted fb-mono">Ticket: {preparedTicket.confirmationId}</span>
                    </div>
                    <div className="fb-wb-kv-grid">
                        <div className="fb-wb-kv">
                            <span className="fb-wb-kv-label">Target URL</span>
                            <span className="fb-wb-kv-value fb-mono">{preparedTicket.url}</span>
                        </div>
                        <div className="fb-wb-kv">
                            <span className="fb-wb-kv-label">Site</span>
                            <span className="fb-wb-kv-value fb-mono">{preparedTicket.site || '(none)'}</span>
                        </div>
                        {preparedTicket.resolvedEndpoint ? (
                            <div className="fb-wb-kv">
                                <span className="fb-wb-kv-label">Hook Override Target</span>
                                <span className="fb-wb-kv-value fb-mono">{preparedTicket.resolvedEndpoint}</span>
                            </div>
                        ) : null}
                    </div>
                </div>
            ) : null}

            {endpointResponse ? (
                <SectionCard
                    title="Response"
                    actions={
                        <div className="fb-row">
                            {endpointResponse.httpStatus !== undefined ? (
                                <PillBadge
                                    tone={
                                        endpointResponse.httpStatus >= 200 && endpointResponse.httpStatus < 300
                                            ? PillTone.Success
                                            : PillTone.Danger
                                    }
                                >
                                    HTTP {endpointResponse.httpStatus}
                                </PillBadge>
                            ) : null}
                            {endpointResponse.redirectBlocked ? (
                                <StatusBadge status="warning" label="Redirect Blocked" />
                            ) : endpointResponse.ok === false ? (
                                <StatusBadge
                                    status={endpointResponse.cancelled ? 'cancelled' : 'failed'}
                                    label={endpointResponse.cancelled ? 'Cancelled' : 'Error'}
                                />
                            ) : (
                                <StatusBadge
                                    status={endpointResponse.businessOk ? 'succeeded' : 'failed'}
                                    label={endpointResponse.businessOk ? 'Business OK' : 'Frappe Exception'}
                                />
                            )}
                            {endpointResponse.byteLength !== undefined ? (
                                <span className="fb-muted">{formatBytes(endpointResponse.byteLength)}</span>
                            ) : null}
                            {endpointResponse.truncated ? (
                                <PillBadge tone={PillTone.Warning}>Truncated at 1 MiB</PillBadge>
                            ) : null}
                        </div>
                    }
                >
                    {endpointResponse.error ? (
                        <div className="fb-banner fb-banner-error">{endpointResponse.error}</div>
                    ) : null}
                    <pre id="out-endpoint" className="fb-pre">
                        {formatPrettyBody(endpointResponse.bodyPreview ?? '')}
                    </pre>
                    {headerEntries.length > 0 ? (
                        <details className="fb-details">
                            <summary>Redacted Response Headers ({headerEntries.length})</summary>
                            <div className="fb-table-wrap" style={{ marginTop: '8px' }}>
                                <table className="fb-table">
                                    <thead>
                                        <tr>
                                            <th>Header</th>
                                            <th>Value</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {headerEntries.map(([k, v]) => (
                                            <tr key={k}>
                                                <td>
                                                    <code className="fb-code-chip">{k}</code>
                                                </td>
                                                <td className="fb-mono">{v}</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </details>
                    ) : null}
                </SectionCard>
            ) : null}
        </div>
    );
}
