import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
    FIELD_PAGE_SIZE,
    FieldFilterMode,
    filterInspectorFields,
    type InspectorFieldFilters,
    type InspectorWebviewAction,
    type TokenizedInspectorField,
} from '../../../src/views/doctype_inspector/protocol';
import { EmptyState, PillBadge, PillTone, StatStrip, type StatItem } from '../../shared/UiPrimitives';

const LAYOUT_FIELDTYPES = new Set(['Section Break', 'Column Break', 'Tab Break']);

function fieldtypeTone(fieldtype: string): PillTone {
    switch (fieldtype) {
        case 'Link':
        case 'Dynamic Link':
            return PillTone.Accent;
        case 'Table':
        case 'Table MultiSelect':
            return PillTone.Warning;
        case 'Runtime':
            return PillTone.Success;
        default:
            return PillTone.Neutral;
    }
}

export function FieldsTab({
    fields,
    propertyOverrides,
    filters,
    onFiltersChange,
    onAction,
}: {
    fields: readonly TokenizedInspectorField[];
    propertyOverrides: number;
    filters: InspectorFieldFilters;
    onFiltersChange: (next: InspectorFieldFilters) => void;
    onAction: (action: InspectorWebviewAction) => void;
}) {
    const [visibleLimit, setVisibleLimit] = useState<number>(FIELD_PAGE_SIZE);
    const sentinelRef = useRef<HTMLDivElement | null>(null);

    const fieldtypes = useMemo(() => {
        const uniq = new Set<string>();
        for (const f of fields) {
            if (f.fieldtype) {
                uniq.add(f.fieldtype);
            }
        }
        return Array.from(uniq).sort((a, b) => a.localeCompare(b));
    }, [fields]);

    const filtered = useMemo(() => filterInspectorFields(fields, filters), [fields, filters]);

    useEffect(() => {
        setVisibleLimit(FIELD_PAGE_SIZE);
    }, [filters.mode, filters.query, filters.requiredOnly, filters.fieldtype, fields]);

    useEffect(() => {
        const node = sentinelRef.current;
        if (!node || visibleLimit >= filtered.length || typeof IntersectionObserver === 'undefined') {
            return;
        }
        const observer = new IntersectionObserver(
            (entries) => {
                if (entries.some((e) => e.isIntersecting)) {
                    setVisibleLimit((prev) => Math.min(filtered.length, prev + FIELD_PAGE_SIZE));
                }
            },
            { rootMargin: '160px' },
        );
        observer.observe(node);
        return () => observer.disconnect();
    }, [visibleLimit, filtered.length]);

    const stats: StatItem[] = useMemo(() => {
        let baseCount = 0;
        let customCount = 0;
        let runtimeCount = 0;
        let reqdCount = 0;
        for (const f of fields) {
            if (f.isRuntime) {
                runtimeCount += 1;
            } else if (f.isCustom) {
                customCount += 1;
            } else {
                baseCount += 1;
            }
            if (f.reqd) {
                reqdCount += 1;
            }
        }
        return [
            { label: 'Total Fields', value: fields.length },
            { label: 'Base', value: baseCount },
            { label: 'Custom', value: customCount, tone: customCount > 0 ? PillTone.Success : undefined },
            ...(runtimeCount > 0 ? [{ label: 'Runtime', value: runtimeCount, tone: PillTone.Accent }] : []),
            { label: 'Required', value: reqdCount, tone: reqdCount > 0 ? PillTone.Warning : undefined },
            {
                label: 'Property Overrides',
                value: propertyOverrides,
                tone: propertyOverrides > 0 ? PillTone.Accent : undefined,
            },
        ];
    }, [fields, propertyOverrides]);

    const visibleRows = filtered.slice(0, visibleLimit);
    const hasFilters =
        filters.mode !== FieldFilterMode.Effective ||
        filters.query.trim().length > 0 ||
        filters.requiredOnly ||
        filters.fieldtype.length > 0;

    const resetFilters = () =>
        onFiltersChange({
            mode: FieldFilterMode.Effective,
            query: '',
            requiredOnly: false,
            fieldtype: '',
        });

    return (
        <div className="fb-stack">
            <StatStrip items={stats} />

            <div className="fb-toolbar">
                <div className="fb-search-wrap">
                    <input
                        id="field-search"
                        type="search"
                        className="fb-input"
                        value={filters.query}
                        onChange={(e) => onFiltersChange({ ...filters, query: e.target.value })}
                        placeholder="Search fields by name, label, type, options, or app…"
                        aria-label="Search fields"
                    />
                    {filters.query ? (
                        <button
                            type="button"
                            className="fb-search-clear"
                            aria-label="Clear field search"
                            onClick={() => onFiltersChange({ ...filters, query: '' })}
                        >
                            ×
                        </button>
                    ) : null}
                </div>

                <div className="fb-toolbar-group">
                    <div className="fb-segmented" role="group" aria-label="Field schema mode">
                        {(
                            [
                                [FieldFilterMode.Effective, 'Effective'],
                                [FieldFilterMode.Base, 'Base Only'],
                                [FieldFilterMode.Custom, 'Custom Only'],
                            ] as const
                        ).map(([mode, label]) => (
                            <button
                                key={mode}
                                type="button"
                                className="fb-seg-btn"
                                data-field-mode={mode}
                                aria-pressed={filters.mode === mode}
                                onClick={() => onFiltersChange({ ...filters, mode })}
                            >
                                {label}
                            </button>
                        ))}
                    </div>

                    <button
                        type="button"
                        className={`fb-btn fb-btn-sm ${filters.requiredOnly ? '' : 'fb-btn-ghost'}`}
                        aria-pressed={filters.requiredOnly}
                        onClick={() => onFiltersChange({ ...filters, requiredOnly: !filters.requiredOnly })}
                    >
                        Required Only
                    </button>

                    <select
                        className="fb-select"
                        aria-label="Filter by field type"
                        value={filters.fieldtype}
                        onChange={(e) => onFiltersChange({ ...filters, fieldtype: e.target.value })}
                    >
                        <option value="">All Types ({fieldtypes.length})</option>
                        {fieldtypes.map((ft) => (
                            <option key={ft} value={ft}>
                                {ft}
                            </option>
                        ))}
                    </select>
                </div>
            </div>

            {filtered.length === 0 ? (
                <EmptyState
                    title="No matching fields"
                    detail="Adjust your search term, provenance mode, or field type filter."
                    action={
                        hasFilters ? (
                            <button type="button" className="fb-btn fb-btn-secondary fb-btn-sm" onClick={resetFilters}>
                                Reset Filters
                            </button>
                        ) : undefined
                    }
                />
            ) : (
                <div className="fb-table-card">
                    <div className="fb-table-scroll">
                        <table className="fb-table fb-table-sticky">
                            <thead>
                                <tr>
                                    <th>Field</th>
                                    <th>Label</th>
                                    <th>Type</th>
                                    <th>Options</th>
                                    <th>Required</th>
                                    <th>Provenance</th>
                                </tr>
                            </thead>
                            <tbody>
                                {visibleRows.map((f) => {
                                    const isBreak = LAYOUT_FIELDTYPES.has(f.fieldtype);
                                    const isDocTypeRef =
                                        (f.fieldtype === 'Link' ||
                                            f.fieldtype === 'Table' ||
                                            f.fieldtype === 'Table MultiSelect') &&
                                        Boolean(f.options.trim()) &&
                                        !f.options.includes('\n');
                                    const provenanceLabel = f.isRuntime
                                        ? `Runtime (${f.runtimeSource ?? 'controller'})`
                                        : f.isCustom
                                          ? `Custom (${f.sourceApp})`
                                          : 'Base';
                                    return (
                                        <tr
                                            key={`${f.fieldname}-${f.sourceApp}-${f.isRuntime ? 'rt' : 'st'}`}
                                            className={isBreak ? 'fb-field-break-row' : undefined}
                                        >
                                            <td>
                                                <code className="fb-code-chip">{f.fieldname}</code>
                                            </td>
                                            <td>{f.label || <span className="fb-muted">—</span>}</td>
                                            <td>
                                                <PillBadge tone={fieldtypeTone(f.fieldtype)}>{f.fieldtype}</PillBadge>
                                            </td>
                                            <td>
                                                {isDocTypeRef ? (
                                                    <button
                                                        type="button"
                                                        className="fb-link-btn"
                                                        title={`Open DocType Inspector for ${f.options}`}
                                                        onClick={() =>
                                                            onAction({
                                                                type: 'openDocTypeInspector',
                                                                doctype: f.options.trim(),
                                                            })
                                                        }
                                                    >
                                                        {f.options}
                                                    </button>
                                                ) : f.options ? (
                                                    <span className="fb-mono">{f.options}</span>
                                                ) : (
                                                    <span className="fb-muted">—</span>
                                                )}
                                            </td>
                                            <td>
                                                {f.reqd ? (
                                                    <PillBadge tone={PillTone.Warning}>Required</PillBadge>
                                                ) : (
                                                    <span className="fb-muted">Optional</span>
                                                )}
                                            </td>
                                            <td>
                                                {f.openToken ? (
                                                    <button
                                                        type="button"
                                                        className="fb-link-btn"
                                                        data-open-token={f.openToken}
                                                        onClick={() =>
                                                            onAction({ type: 'openFile', token: f.openToken! })
                                                        }
                                                    >
                                                        <PillBadge
                                                            tone={
                                                                f.isRuntime
                                                                    ? PillTone.Accent
                                                                    : f.isCustom
                                                                      ? PillTone.Success
                                                                      : PillTone.Neutral
                                                            }
                                                        >
                                                            {provenanceLabel}
                                                        </PillBadge>
                                                    </button>
                                                ) : (
                                                    <PillBadge
                                                        tone={
                                                            f.isRuntime
                                                                ? PillTone.Accent
                                                                : f.isCustom
                                                                  ? PillTone.Success
                                                                  : PillTone.Neutral
                                                        }
                                                    >
                                                        {provenanceLabel}
                                                    </PillBadge>
                                                )}
                                            </td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                        <div ref={sentinelRef} />
                    </div>
                    <div className="fb-table-footer">
                        <span>
                            Showing <strong>{visibleRows.length}</strong> of <strong>{filtered.length}</strong> matching
                            fields{filtered.length !== fields.length ? ` (${fields.length} total)` : ''}
                        </span>
                        {visibleRows.length < filtered.length ? (
                            <div className="fb-row">
                                <button
                                    type="button"
                                    className="fb-btn fb-btn-secondary fb-btn-sm"
                                    onClick={() =>
                                        setVisibleLimit((prev) => Math.min(filtered.length, prev + FIELD_PAGE_SIZE))
                                    }
                                >
                                    Load More
                                </button>
                                <button
                                    type="button"
                                    className="fb-btn fb-btn-ghost fb-btn-sm"
                                    onClick={() => setVisibleLimit(filtered.length)}
                                >
                                    Show All ({filtered.length})
                                </button>
                            </div>
                        ) : null}
                    </div>
                </div>
            )}
        </div>
    );
}
