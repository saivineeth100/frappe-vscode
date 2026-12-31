/**
 * Browser-safe protocol, enums, filtering, and dynamic SVG layout calculation
 * for the DocType Relationship Graph React webview (F070).
 * Zero `vscode` or Node built-in imports.
 */

export const GRAPH_ALLOWED_MESSAGES: ReadonlySet<string> = new Set<string>([
    'ready',
    'center',
    'openPath',
    'openInspector',
]);

export const MAX_GRAPH_NODES = 200;
export const MAX_GRAPH_EDGES = 1000;
export const SVG_DIRECTION_CAP = 18;
export const LIST_DIRECTION_CAP = 100;

export const GraphViewMode = {
    Graph: 'graph',
    List: 'list',
} as const;
export type GraphViewMode = (typeof GraphViewMode)[keyof typeof GraphViewMode];

export const GraphEdgeKind = {
    All: 'all',
    Link: 'Link',
    Table: 'Table',
    DynamicLink: 'Dynamic Link',
} as const;
export type GraphEdgeKind = (typeof GraphEdgeKind)[keyof typeof GraphEdgeKind];

export interface GraphIncomingEdge {
    readonly source_doctype: string;
    readonly app: string;
    readonly fieldname: string;
    readonly fieldtype: string;
    readonly source: string;
    readonly is_custom: boolean;
}

export interface GraphOutgoingEdge {
    readonly fieldname: string;
    readonly label: string;
    readonly fieldtype: string;
    readonly target_doctype: string;
    readonly source: string;
    readonly is_custom: boolean;
}

export interface TokenizedDocTypeGraphPayload {
    readonly center: {
        readonly doctype: string;
        readonly app: string;
        readonly module: string;
        readonly istable: boolean;
        readonly issingle: boolean;
        readonly is_submittable: boolean;
        readonly is_tree: boolean;
        readonly field_count: number;
        readonly openToken?: string;
    };
    readonly incoming: readonly GraphIncomingEdge[];
    readonly outgoing: readonly GraphOutgoingEdge[];
    readonly customizations: {
        readonly custom_fields_by_app: Readonly<Record<string, number>>;
        readonly property_setter_count: number;
        readonly doc_events_count: number;
        readonly override_count: number;
        readonly client_script_count: number;
    };
    readonly counts: {
        readonly totalIncoming: number;
        readonly shownIncoming: number;
        readonly totalOutgoing: number;
        readonly shownOutgoing: number;
        readonly truncated: boolean;
        readonly maxNodes: number;
        readonly maxEdges: number;
    };
}

export interface GraphUiState {
    readonly viewMode: GraphViewMode;
    readonly showIncoming: boolean;
    readonly showOutgoing: boolean;
    readonly customOnly: boolean;
    readonly kindFilter: GraphEdgeKind;
    readonly searchQuery: string;
}

export function createDefaultGraphUiState(): GraphUiState {
    return {
        viewMode: GraphViewMode.Graph,
        showIncoming: true,
        showOutgoing: true,
        customOnly: false,
        kindFilter: GraphEdgeKind.All,
        searchQuery: '',
    };
}

export function filterGraphEdges<
    T extends { readonly fieldname: string; readonly fieldtype: string; readonly is_custom: boolean },
>(
    items: readonly T[],
    getDocTypeName: (item: T) => string,
    filters: Pick<GraphUiState, 'customOnly' | 'kindFilter' | 'searchQuery'>,
): T[] {
    const q = filters.searchQuery.trim().toLowerCase();
    return items.filter((item) => {
        if (filters.customOnly && !item.is_custom) {
            return false;
        }
        if (filters.kindFilter !== GraphEdgeKind.All) {
            const ft = item.fieldtype || '';
            const matchesKind =
                filters.kindFilter === GraphEdgeKind.Table
                    ? ft === 'Table' || ft === 'Table MultiSelect'
                    : ft === filters.kindFilter;
            if (!matchesKind) {
                return false;
            }
        }
        if (q) {
            const hay = `${getDocTypeName(item)} ${item.fieldname} ${item.fieldtype}`.toLowerCase();
            if (!hay.includes(q)) {
                return false;
            }
        }
        return true;
    });
}

export interface PositionedGraphNode<T> {
    readonly item: T;
    readonly x: number;
    readonly y: number;
    readonly width: number;
    readonly height: number;
    readonly pathD: string;
    readonly labelX: number;
    readonly labelY: number;
    readonly labelWidth: number;
    readonly labelText: string;
}

export interface ComputedGraphLayout {
    readonly canvasWidth: number;
    readonly canvasHeight: number;
    readonly centerX: number;
    readonly centerY: number;
    readonly centerWidth: number;
    readonly centerHeight: number;
    readonly incomingNodes: readonly PositionedGraphNode<GraphIncomingEdge>[];
    readonly outgoingNodes: readonly PositionedGraphNode<GraphOutgoingEdge>[];
}

function truncateLabel(text: string, maxChars: number): string {
    if (text.length <= maxChars) {
        return text;
    }
    return `${text.slice(0, Math.max(1, maxChars - 1))}…`;
}

/**
 * Pure dynamic SVG layout for incoming + center + outgoing DocType nodes.
 * Expands `canvasHeight` based on row count so nodes are never clipped vertically.
 */
export function computeGraphLayout(
    incoming: readonly GraphIncomingEdge[],
    outgoing: readonly GraphOutgoingEdge[],
): ComputedGraphLayout {
    const nodeW = 232;
    const nodeH = 46;
    const rowStep = 60;
    const padY = 44;
    const centerW = 256;
    const centerH = 104;

    const leftX = 36;
    const centerX = 468;
    const rightX = 924;
    const canvasWidth = rightX + nodeW + 36;

    const maxRows = Math.max(1, incoming.length, outgoing.length);
    const contentHeight = padY * 2 + maxRows * rowStep;
    const canvasHeight = Math.max(520, contentHeight);
    const centerY = Math.round((canvasHeight - centerH) / 2);
    const centerMidY = centerY + centerH / 2;

    const incomingStartY = Math.round((canvasHeight - Math.max(1, incoming.length) * rowStep) / 2);
    const incomingNodes: PositionedGraphNode<GraphIncomingEdge>[] = incoming.map((item, idx) => {
        const y = incomingStartY + idx * rowStep;
        const midY = y + nodeH / 2;
        const sx = leftX + nodeW;
        const ex = centerX - 6;
        const pathD = `M ${sx} ${midY} C ${sx + 96} ${midY}, ${ex - 96} ${centerMidY}, ${ex} ${centerMidY}`;
        const labelText = truncateLabel(item.fieldname, 22);
        const labelWidth = Math.max(46, Math.min(152, labelText.length * 6.4 + 14));
        return {
            item,
            x: leftX,
            y,
            width: nodeW,
            height: nodeH,
            pathD,
            labelX: sx + 14,
            labelY: midY - 10,
            labelWidth,
            labelText,
        };
    });

    const outgoingStartY = Math.round((canvasHeight - Math.max(1, outgoing.length) * rowStep) / 2);
    const outgoingNodes: PositionedGraphNode<GraphOutgoingEdge>[] = outgoing.map((item, idx) => {
        const y = outgoingStartY + idx * rowStep;
        const midY = y + nodeH / 2;
        const sx = centerX + centerW;
        const ex = rightX - 6;
        const pathD = `M ${sx} ${centerMidY} C ${sx + 96} ${centerMidY}, ${ex - 96} ${midY}, ${ex} ${midY}`;
        const labelText = truncateLabel(item.fieldname, 22);
        const labelWidth = Math.max(46, Math.min(152, labelText.length * 6.4 + 14));
        return {
            item,
            x: rightX,
            y,
            width: nodeW,
            height: nodeH,
            pathD,
            labelX: ex - labelWidth - 12,
            labelY: midY - 10,
            labelWidth,
            labelText,
        };
    });

    return {
        canvasWidth,
        canvasHeight,
        centerX,
        centerY,
        centerWidth: centerW,
        centerHeight: centerH,
        incomingNodes,
        outgoingNodes,
    };
}
