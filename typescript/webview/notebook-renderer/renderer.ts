import {
    computeChartSeries,
    getNumericColumnIndices,
    isNotebookTablePayload,
    MAX_CHART_POINTS,
    NotebookTableShape,
    tableToCsv,
    tableToJsonRecords,
    tableToMarkdown,
    type NotebookTablePayload,
} from '../../src/notebook/tablePayload';
import {
    ChartKind,
    createInitialViewState,
    cycleSortState,
    filterAndSortRowIndices,
    formatCellPreview,
    PAGE_SIZE_OPTIONS,
    paginateIndices,
    RendererViewMode,
    toggleColumnVisibility,
    type TableViewState,
} from './renderCore';
import cssText from './renderer.css';

interface OutputItemLike {
    readonly id: string;
    readonly mime: string;
    json(): unknown;
}

interface RendererExports {
    renderOutputItem(outputItem: OutputItemLike, element: HTMLElement): void;
}

const SVG_NS = 'http://www.w3.org/2000/svg';

function el<K extends keyof HTMLElementTagNameMap>(
    tag: K,
    className?: string,
    text?: string,
): HTMLElementTagNameMap[K] {
    const node = document.createElement(tag);
    if (className) {
        node.className = className;
    }
    if (text !== undefined) {
        node.textContent = text;
    }
    return node;
}

function svgEl<K extends keyof SVGElementTagNameMap>(
    tag: K,
    attrs?: Readonly<Record<string, string | number>>,
    text?: string,
): SVGElementTagNameMap[K] {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
        for (const [k, v] of Object.entries(attrs)) {
            node.setAttribute(k, String(v));
        }
    }
    if (text !== undefined) {
        node.textContent = text;
    }
    return node;
}

function attachStyles(shadow: ShadowRoot): void {
    if (typeof CSSStyleSheet === 'function' && 'adoptedStyleSheets' in shadow) {
        try {
            const sheet = new CSSStyleSheet();
            sheet.replaceSync(cssText);
            shadow.adoptedStyleSheets = [sheet];
            return;
        } catch {
            // Fall back to a scoped <style> node inside Shadow DOM.
        }
    }
    const style = document.createElement('style');
    style.textContent = cssText;
    shadow.appendChild(style);
}

function formatDrawerValue(val: unknown): string {
    if (val === null || val === undefined) {
        return 'null';
    }
    if (typeof val === 'object') {
        try {
            return JSON.stringify(val, null, 2);
        } catch {
            return String(val);
        }
    }
    return String(val);
}

function buildSvgChart(payload: NotebookTablePayload, state: TableViewState): HTMLElement {
    const wrap = el('div');
    const series = computeChartSeries(payload, state.xColIndex, state.yColIndex, MAX_CHART_POINTS);
    if (series.points.length === 0) {
        wrap.appendChild(el('div', 'fn-empty', 'No finite numeric values found in selected Y-axis column.'));
        return wrap;
    }

    const width = 760;
    const height = 250;
    const padLeft = 56;
    const padRight = 20;
    const padTop = 18;
    const padBottom = 52;
    const plotW = width - padLeft - padRight;
    const plotH = height - padTop - padBottom;

    const minVal = state.chartKind === ChartKind.Bar ? Math.min(0, series.minValue) : series.minValue;
    const maxVal = state.chartKind === ChartKind.Bar ? Math.max(0, series.maxValue) : series.maxValue;
    const span = maxVal - minVal || 1;
    const toY = (val: number) => padTop + plotH - ((val - minVal) / span) * plotH;

    const svg = svgEl('svg', {
        class: 'fn-chart-svg',
        viewBox: `0 0 ${width} ${height}`,
        role: 'img',
        'aria-label': `${state.chartKind === ChartKind.Bar ? 'Bar' : 'Line'} chart of ${series.yColumnName} by ${series.xColumnName}`,
    });

    // Horizontal gridlines & Y ticks
    const tickCount = 4;
    for (let i = 0; i <= tickCount; i += 1) {
        const val = minVal + (span * i) / tickCount;
        const y = toY(val);
        svg.appendChild(
            svgEl('line', {
                x1: padLeft,
                y1: y,
                x2: width - padRight,
                y2: y,
                stroke: 'var(--vscode-panel-border, rgba(128,128,128,0.3))',
                'stroke-width': 1,
            }),
        );
        const label = Math.abs(val) >= 1000 ? val.toFixed(0) : Number.isInteger(val) ? String(val) : val.toFixed(2);
        svg.appendChild(
            svgEl(
                'text',
                {
                    x: padLeft - 6,
                    y: y + 4,
                    'text-anchor': 'end',
                    fill: 'var(--vscode-descriptionForeground, #9a9a9a)',
                    'font-size': 10,
                },
                label,
            ),
        );
    }

    const n = series.points.length;
    const step = plotW / Math.max(1, n);
    const baselineY = toY(Math.min(Math.max(0, minVal), maxVal));

    if (state.chartKind === ChartKind.Bar) {
        const barW = Math.max(2, step * 0.68);
        series.points.forEach((pt, idx) => {
            const x = padLeft + idx * step + (step - barW) / 2;
            const yVal = toY(pt.value);
            const rectY = Math.min(yVal, baselineY);
            const rectH = Math.max(1, Math.abs(baselineY - yVal));
            const rect = svgEl('rect', {
                x,
                y: rectY,
                width: barW,
                height: rectH,
                rx: 2,
                fill: 'var(--vscode-button-background, #0e639c)',
            });
            rect.appendChild(svgEl('title', undefined, `${pt.label}: ${pt.value}`));
            svg.appendChild(rect);
        });
    } else {
        const coords = series.points.map((pt, idx) => ({
            x: padLeft + idx * step + step / 2,
            y: toY(pt.value),
            pt,
        }));
        const d = coords.map((c, idx) => `${idx === 0 ? 'M' : 'L'} ${c.x} ${c.y}`).join(' ');
        svg.appendChild(
            svgEl('path', {
                d,
                fill: 'none',
                stroke: 'var(--vscode-button-background, #0e639c)',
                'stroke-width': 2,
            }),
        );
        coords.forEach(({ x, y, pt }) => {
            const dot = svgEl('circle', {
                cx: x,
                cy: y,
                r: 3.5,
                fill: 'var(--vscode-button-background, #0e639c)',
            });
            dot.appendChild(svgEl('title', undefined, `${pt.label}: ${pt.value}`));
            svg.appendChild(dot);
        });
    }

    // Sparse X-axis labels to avoid overlap
    const labelStride = Math.max(1, Math.ceil(n / 8));
    series.points.forEach((pt, idx) => {
        if (idx % labelStride !== 0 && idx !== n - 1) {
            return;
        }
        const x = padLeft + idx * step + step / 2;
        const short = pt.label.length > 14 ? `${pt.label.slice(0, 13)}…` : pt.label;
        svg.appendChild(
            svgEl(
                'text',
                {
                    x,
                    y: height - 18,
                    'text-anchor': 'middle',
                    fill: 'var(--vscode-descriptionForeground, #9a9a9a)',
                    'font-size': 10,
                },
                short,
            ),
        );
    });

    wrap.appendChild(svg);
    if (series.capped) {
        wrap.appendChild(
            el(
                'div',
                'fn-badge fn-badge-warn',
                `Showing first ${MAX_CHART_POINTS} of ${series.totalNumericRows} numeric points`,
            ),
        );
    }
    return wrap;
}

function mountTableWidget(container: HTMLElement, payload: NotebookTablePayload): void {
    const shadow = container.shadowRoot ?? container.attachShadow({ mode: 'open' });
    shadow.replaceChildren();
    attachStyles(shadow);

    const numericCols = getNumericColumnIndices(payload);
    let state: TableViewState = createInitialViewState(payload, numericCols[0] ?? 0);
    let columnMenuOpen = false;
    let copyStatus = '';
    let copyTimer: number | undefined;
    let searchTimer: number | undefined;

    const root = el('div', 'fn-card');
    shadow.appendChild(root);

    const setCopyFeedback = (label: string) => {
        copyStatus = label;
        if (copyTimer !== undefined) {
            window.clearTimeout(copyTimer);
        }
        render();
        copyTimer = window.setTimeout(() => {
            copyStatus = '';
            copyTimer = undefined;
            render();
        }, 1600);
    };

    const copyText = (text: string, label: string) => {
        if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
            navigator.clipboard.writeText(text).then(
                () => setCopyFeedback(`Copied ${label}`),
                () => setCopyFeedback('Copy blocked'),
            );
            return;
        }
        setCopyFeedback('Clipboard unavailable');
    };

    const renderToolbar = (filteredCount: number): HTMLElement => {
        const bar = el('div', 'fn-toolbar');
        const left = el('div', 'fn-group');
        if (payload.title) {
            left.appendChild(el('span', 'fn-title', payload.title));
        }
        const total = Math.max(payload.totalRows, payload.rows.length);
        const countLabel =
            filteredCount !== payload.rows.length
                ? `${filteredCount} / ${payload.rows.length} rows`
                : `${total} row${total === 1 ? '' : 's'} · ${payload.columns.length} col${payload.columns.length === 1 ? '' : 's'}`;
        left.appendChild(el('span', 'fn-badge', countLabel));
        if (payload.truncated) {
            const why = payload.truncationReason === 'byte_limit' ? '768 KiB cap' : 'row cap';
            left.appendChild(el('span', 'fn-badge fn-badge-warn', `Truncated (${why})`));
        }

        const right = el('div', 'fn-group');
        const search = el('input', 'fn-input');
        search.type = 'search';
        search.placeholder = 'Filter rows…';
        search.value = state.query;
        search.setAttribute('aria-label', 'Filter table rows');
        search.addEventListener('input', () => {
            const nextQuery = search.value;
            if (searchTimer !== undefined) {
                window.clearTimeout(searchTimer);
            }
            searchTimer = window.setTimeout(() => {
                searchTimer = undefined;
                state = { ...state, query: nextQuery, page: 0, selectedRowIndex: undefined };
                render();
                const restored = shadow.querySelector('input[type="search"]') as HTMLInputElement | null;
                if (restored) {
                    restored.focus();
                    restored.setSelectionRange(nextQuery.length, nextQuery.length);
                }
            }, 120);
        });
        right.appendChild(search);

        const seg = el('div', 'fn-seg');
        const modes: Array<{ id: RendererViewMode; label: string }> = [
            { id: RendererViewMode.Table, label: 'Table' },
            ...(numericCols.length > 0 ? [{ id: RendererViewMode.Chart, label: 'Chart' }] : []),
            { id: RendererViewMode.Json, label: 'JSON' },
        ];
        modes.forEach((m) => {
            const btn = el('button', state.mode === m.id ? 'fn-btn fn-btn-active' : 'fn-btn', m.label);
            btn.type = 'button';
            btn.addEventListener('click', () => {
                state = { ...state, mode: m.id };
                columnMenuOpen = false;
                render();
            });
            seg.appendChild(btn);
        });
        right.appendChild(seg);

        if (state.mode === RendererViewMode.Table && payload.columns.length > 1) {
            const wrap = el('div', 'fn-col-menu-wrap');
            const toggleBtn = el('button', 'fn-btn', 'Columns');
            toggleBtn.type = 'button';
            toggleBtn.addEventListener('click', () => {
                columnMenuOpen = !columnMenuOpen;
                render();
            });
            wrap.appendChild(toggleBtn);
            if (columnMenuOpen) {
                const pop = el('div', 'fn-col-popover');
                payload.columns.forEach((col, idx) => {
                    const label = el('label', 'fn-col-option');
                    const cb = document.createElement('input');
                    cb.type = 'checkbox';
                    cb.checked = !state.hiddenColumns.has(idx);
                    cb.addEventListener('change', () => {
                        state = {
                            ...state,
                            hiddenColumns: toggleColumnVisibility(state.hiddenColumns, idx, payload.columns.length),
                        };
                        render();
                    });
                    label.appendChild(cb);
                    label.appendChild(el('span', undefined, col.name));
                    pop.appendChild(label);
                });
                wrap.appendChild(pop);
            }
            right.appendChild(wrap);
        }

        const copyCsv = el('button', 'fn-btn', 'CSV');
        copyCsv.type = 'button';
        copyCsv.title = 'Copy table as CSV';
        copyCsv.addEventListener('click', () => copyText(tableToCsv(payload), 'CSV'));
        right.appendChild(copyCsv);

        const copyJson = el('button', 'fn-btn', 'Copy JSON');
        copyJson.type = 'button';
        copyJson.title = 'Copy records as JSON';
        copyJson.addEventListener('click', () => {
            const data =
                payload.shape === NotebookTableShape.KeyValue
                    ? Object.fromEntries(payload.rows.map((r) => [String(r[0]), r[1]]))
                    : tableToJsonRecords(payload);
            copyText(JSON.stringify(data, null, 2), 'JSON');
        });
        right.appendChild(copyJson);

        const copyMd = el('button', 'fn-btn', 'MD');
        copyMd.type = 'button';
        copyMd.title = 'Copy table as Markdown';
        copyMd.addEventListener('click', () => copyText(tableToMarkdown(payload, payload.rows.length), 'Markdown'));
        right.appendChild(copyMd);

        if (copyStatus) {
            right.appendChild(el('span', 'fn-copy-status', copyStatus));
        }

        bar.appendChild(left);
        bar.appendChild(right);
        return bar;
    };

    const renderTableBody = (filteredIndices: readonly number[]): HTMLElement[] => {
        const nodes: HTMLElement[] = [];
        const visibleColIndices = payload.columns.map((_, idx) => idx).filter((idx) => !state.hiddenColumns.has(idx));
        const pageSlice = paginateIndices(filteredIndices, state.page, state.pageSize);
        if (pageSlice.page !== state.page) {
            state = { ...state, page: pageSlice.page };
        }

        const scroller = el('div', 'fn-table-scroll');
        const table = el('table', payload.shape === NotebookTableShape.KeyValue ? 'fn-table fn-kv-table' : 'fn-table');

        const thead = el('thead');
        const headRow = el('tr');
        visibleColIndices.forEach((colIdx) => {
            const col = payload.columns[colIdx];
            const th = el('th');
            th.title = `Sort by ${col.name} (${col.inferredType})`;
            const inner = el('span', 'fn-th-inner');
            inner.appendChild(el('span', undefined, col.name));
            if (state.sort?.columnIndex === colIdx) {
                inner.appendChild(el('span', undefined, state.sort.direction === 'asc' ? '▲' : '▼'));
            }
            inner.appendChild(el('span', 'fn-th-type', col.inferredType));
            th.appendChild(inner);
            th.addEventListener('click', () => {
                state = { ...state, sort: cycleSortState(state.sort, colIdx), page: 0 };
                render();
            });
            headRow.appendChild(th);
        });
        thead.appendChild(headRow);
        table.appendChild(thead);

        const tbody = el('tbody');
        if (pageSlice.items.length === 0) {
            const emptyRow = el('tr');
            const td = el('td', 'fn-empty', 'No rows match the current filter.');
            td.colSpan = Math.max(1, visibleColIndices.length);
            emptyRow.appendChild(td);
            tbody.appendChild(emptyRow);
        } else {
            pageSlice.items.forEach((rowIdx) => {
                const row = payload.rows[rowIdx];
                const tr = el('tr', state.selectedRowIndex === rowIdx ? 'fn-row-selected' : undefined);
                tr.title = 'Click to inspect full row details';
                visibleColIndices.forEach((colIdx) => {
                    const preview = formatCellPreview(row[colIdx]);
                    const td = el('td', `fn-val-${preview.kind}`, preview.text);
                    tr.appendChild(td);
                });
                tr.addEventListener('click', () => {
                    state = {
                        ...state,
                        selectedRowIndex: state.selectedRowIndex === rowIdx ? undefined : rowIdx,
                    };
                    render();
                });
                tbody.appendChild(tr);
            });
        }
        table.appendChild(tbody);
        scroller.appendChild(table);
        nodes.push(scroller);

        if (state.selectedRowIndex !== undefined && payload.rows[state.selectedRowIndex]) {
            const selected = payload.rows[state.selectedRowIndex];
            const drawer = el('div', 'fn-drawer');
            const head = el('div', 'fn-drawer-head');
            head.appendChild(el('span', undefined, `Row #${state.selectedRowIndex + 1} Details`));
            const closeBtn = el('button', 'fn-btn', 'Close');
            closeBtn.type = 'button';
            closeBtn.addEventListener('click', () => {
                state = { ...state, selectedRowIndex: undefined };
                render();
            });
            head.appendChild(closeBtn);
            drawer.appendChild(head);

            const grid = el('div', 'fn-drawer-grid');
            payload.columns.forEach((col, colIdx) => {
                grid.appendChild(el('div', 'fn-drawer-key', col.name));
                grid.appendChild(el('pre', 'fn-drawer-val', formatDrawerValue(selected[colIdx])));
            });
            drawer.appendChild(grid);
            nodes.push(drawer);
        }

        const footer = el('div', 'fn-footer');
        const info =
            pageSlice.total === 0
                ? '0 matching rows'
                : `Rows ${pageSlice.start + 1}–${pageSlice.end} of ${pageSlice.total} · Click a row for full values`;
        footer.appendChild(el('span', undefined, info));

        const pager = el('div', 'fn-group');
        const sizeSelect = el('select', 'fn-select');
        sizeSelect.setAttribute('aria-label', 'Rows per page');
        PAGE_SIZE_OPTIONS.forEach((size) => {
            const opt = el('option', undefined, `${size} / page`);
            opt.value = String(size);
            opt.selected = state.pageSize === size;
            sizeSelect.appendChild(opt);
        });
        sizeSelect.addEventListener('change', () => {
            state = { ...state, pageSize: Number(sizeSelect.value) || PAGE_SIZE_OPTIONS[0], page: 0 };
            render();
        });
        pager.appendChild(sizeSelect);

        const prev = el('button', 'fn-btn', 'Prev');
        prev.type = 'button';
        prev.disabled = pageSlice.page <= 0;
        prev.addEventListener('click', () => {
            state = { ...state, page: Math.max(0, pageSlice.page - 1) };
            render();
        });
        pager.appendChild(prev);
        pager.appendChild(el('span', undefined, `Page ${pageSlice.page + 1} / ${pageSlice.pageCount}`));

        const next = el('button', 'fn-btn', 'Next');
        next.type = 'button';
        next.disabled = pageSlice.page + 1 >= pageSlice.pageCount;
        next.addEventListener('click', () => {
            state = { ...state, page: Math.min(pageSlice.pageCount - 1, pageSlice.page + 1) };
            render();
        });
        pager.appendChild(next);
        footer.appendChild(pager);
        nodes.push(footer);
        return nodes;
    };

    const renderChartSection = (): HTMLElement => {
        const containerNode = el('div');
        const controls = el('div', 'fn-chart-controls');

        const kindSeg = el('div', 'fn-seg');
        [ChartKind.Bar, ChartKind.Line].forEach((kind) => {
            const b = el(
                'button',
                state.chartKind === kind ? 'fn-btn fn-btn-active' : 'fn-btn',
                kind === ChartKind.Bar ? 'Bar' : 'Line',
            );
            b.type = 'button';
            b.addEventListener('click', () => {
                state = { ...state, chartKind: kind };
                render();
            });
            kindSeg.appendChild(b);
        });
        controls.appendChild(kindSeg);

        controls.appendChild(el('span', undefined, 'X:'));
        const xSel = el('select', 'fn-select');
        xSel.setAttribute('aria-label', 'X-axis column');
        payload.columns.forEach((col, idx) => {
            const opt = el('option', undefined, col.name);
            opt.value = String(idx);
            opt.selected = state.xColIndex === idx;
            xSel.appendChild(opt);
        });
        xSel.addEventListener('change', () => {
            state = { ...state, xColIndex: Number(xSel.value) || 0 };
            render();
        });
        controls.appendChild(xSel);

        controls.appendChild(el('span', undefined, 'Y:'));
        const ySel = el('select', 'fn-select');
        ySel.setAttribute('aria-label', 'Y-axis numeric column');
        numericCols.forEach((colIdx) => {
            const opt = el('option', undefined, payload.columns[colIdx].name);
            opt.value = String(colIdx);
            opt.selected = state.yColIndex === colIdx;
            ySel.appendChild(opt);
        });
        ySel.addEventListener('change', () => {
            state = { ...state, yColIndex: Number(ySel.value) || numericCols[0] };
            render();
        });
        controls.appendChild(ySel);

        const wrap = el('div', 'fn-chart-wrap');
        wrap.appendChild(controls);
        wrap.appendChild(buildSvgChart(payload, state));
        containerNode.appendChild(wrap);
        return containerNode;
    };

    const render = () => {
        root.replaceChildren();
        if (payload.rows.length === 0) {
            root.appendChild(renderToolbar(0));
            root.appendChild(el('div', 'fn-empty', 'Empty result set (0 rows).'));
            return;
        }
        const filtered = filterAndSortRowIndices(payload, state.query, state.sort);
        root.appendChild(renderToolbar(filtered.length));

        switch (state.mode) {
            case RendererViewMode.Chart:
                root.appendChild(renderChartSection());
                return;
            case RendererViewMode.Json: {
                const data =
                    payload.shape === NotebookTableShape.KeyValue
                        ? Object.fromEntries(payload.rows.map((r) => [String(r[0]), r[1]]))
                        : tableToJsonRecords(payload);
                root.appendChild(el('pre', 'fn-json-pre', JSON.stringify(data, null, 2)));
                return;
            }
            case RendererViewMode.Table:
                renderTableBody(filtered).forEach((node) => root.appendChild(node));
                return;
        }
    };

    render();
}

export function activate(): RendererExports {
    return {
        renderOutputItem(outputItem: OutputItemLike, element: HTMLElement): void {
            let raw: unknown;
            try {
                raw = outputItem.json();
            } catch {
                const err = el('div', 'fn-empty', 'Invalid Frappe table output payload.');
                element.replaceChildren(err);
                return;
            }
            if (!isNotebookTablePayload(raw)) {
                const err = el('div', 'fn-empty', 'Unsupported Frappe table output schema.');
                element.replaceChildren(err);
                return;
            }
            mountTableWidget(element, raw);
        },
    };
}
