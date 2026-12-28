import { FrappeMajorVersion, TestNodeKind } from './frappeTestCore';

/**
 * Pure version-aware Frappe test selection planner & argv builder.
 *
 * Maps a VS Code Testing selection + exclusion set onto the narrowest exact
 * `bench run-tests` invocations without ever silently widening a subset.
 */

export const RunSelectorKind = {
    All: 'all',
    App: 'app',
    ModuleDef: 'moduleDef',
    ModuleList: 'moduleList',
    Module: 'module',
    Case: 'case',
} as const;
export type RunSelectorKind = (typeof RunSelectorKind)[keyof typeof RunSelectorKind];

export type RunTestsSelector =
    | { readonly kind: typeof RunSelectorKind.All }
    | { readonly kind: typeof RunSelectorKind.App; readonly app: string }
    | { readonly kind: typeof RunSelectorKind.ModuleDef; readonly app: string; readonly moduleDef: string }
    | {
          readonly kind: typeof RunSelectorKind.ModuleList;
          readonly app: string;
          readonly modules: readonly string[];
      }
    | { readonly kind: typeof RunSelectorKind.Module; readonly app: string; readonly module: string }
    | {
          readonly kind: typeof RunSelectorKind.Case;
          readonly app: string;
          readonly module: string;
          readonly caseName: string;
          readonly tests?: readonly string[];
      };

export interface PlanNode {
    readonly id: string;
    readonly kind: TestNodeKind;
    readonly appName: string;
    readonly moduleDotted?: string;
    readonly moduleDefName?: string;
    readonly doctypeName?: string;
    readonly isChildTableDocType?: boolean;
    readonly className?: string;
    readonly runtimeNames?: readonly string[];
    readonly casesUnknown?: boolean;
    readonly children: readonly PlanNode[];
}

export interface PlannedInvocation {
    readonly selector: RunTestsSelector;
    readonly leafIds: readonly string[];
    readonly rootId: string;
    readonly label: string;
}

export interface RejectedSelection {
    readonly nodeId: string;
    readonly reason: string;
}

export interface TestRunPlan {
    readonly invocations: readonly PlannedInvocation[];
    readonly rejected: readonly RejectedSelection[];
}

export interface BuildArgvOptions {
    readonly site: string;
    readonly selector: RunTestsSelector;
    readonly verbose?: boolean;
    readonly junitXmlPath?: string;
    readonly moduleListFilePath?: string;
}

interface PendingMethodBatch {
    readonly app: string;
    readonly module: string;
    readonly caseName: string;
    readonly rootId: string;
    readonly runtimeNames: string[];
    readonly leafIds: string[];
}

function indexTree(
    nodes: readonly PlanNode[],
    parentById: Map<string, string>,
    nodeById: Map<string, PlanNode>,
    parentId?: string,
): void {
    for (const node of nodes) {
        nodeById.set(node.id, node);
        if (parentId !== undefined) {
            parentById.set(node.id, parentId);
        }
        indexTree(node.children, parentById, nodeById, node.id);
    }
}

function hasExcludedDescendant(node: PlanNode, excludeIds: ReadonlySet<string>): boolean {
    if (excludeIds.size === 0) {
        return false;
    }
    for (const child of node.children) {
        if (excludeIds.has(child.id) || hasExcludedDescendant(child, excludeIds)) {
            return true;
        }
    }
    return false;
}

function collectLeafIds(node: PlanNode, excludeIds: ReadonlySet<string>, out: string[]): void {
    if (excludeIds.has(node.id)) {
        return;
    }
    if (node.kind === TestNodeKind.Case || (node.kind === TestNodeKind.Method && node.children.length === 0)) {
        out.push(node.id);
        return;
    }
    for (const child of node.children) {
        collectLeafIds(child, excludeIds, out);
    }
}

function collectFileChildren(node: PlanNode, excludeIds: ReadonlySet<string>): PlanNode[] {
    const files: PlanNode[] = [];
    for (const child of node.children) {
        if (excludeIds.has(child.id)) {
            continue;
        }
        if (child.kind === TestNodeKind.File) {
            files.push(child);
        }
    }
    return files;
}

function isPureNonTableDocTypeModule(moduleNode: PlanNode, files: readonly PlanNode[]): boolean {
    if (!moduleNode.moduleDefName || files.length === 0) {
        return false;
    }
    return files.every(
        (file) =>
            typeof file.doctypeName === 'string' &&
            file.doctypeName.length > 0 &&
            file.isChildTableDocType === false &&
            file.moduleDefName === moduleNode.moduleDefName,
    );
}

function deduplicateIncludes(
    roots: readonly PlanNode[],
    includeIds: readonly string[] | undefined,
    parentById: ReadonlyMap<string, string>,
    nodeById: ReadonlyMap<string, PlanNode>,
): PlanNode[] {
    if (!includeIds || includeIds.length === 0) {
        return [...roots];
    }
    const includeSet = new Set(includeIds);
    const deduped: PlanNode[] = [];
    const seen = new Set<string>();

    for (const id of includeIds) {
        if (seen.has(id)) {
            continue;
        }
        const node = nodeById.get(id);
        if (!node) {
            continue;
        }
        let hasIncludedAncestor = false;
        let cursor = parentById.get(id);
        while (cursor !== undefined) {
            if (includeSet.has(cursor)) {
                hasIncludedAncestor = true;
                break;
            }
            cursor = parentById.get(cursor);
        }
        if (!hasIncludedAncestor) {
            seen.add(id);
            deduped.push(node);
        }
    }
    return deduped;
}

function addMethodToBatch(
    node: PlanNode,
    excludeIds: ReadonlySet<string>,
    batches: Map<string, PendingMethodBatch>,
    rejected: RejectedSelection[],
): void {
    if (node.casesUnknown) {
        const clsHint = node.className ? ` class "${node.className}"` : ' parent class';
        rejected.push({
            nodeId: node.id,
            reason: `Dynamic @parameterized.expand test cannot be targeted individually; run the${clsHint} or file instead.`,
        });
        return;
    }
    if (!node.moduleDotted || !node.className) {
        rejected.push({ nodeId: node.id, reason: 'Missing module or test class metadata for selected test.' });
        return;
    }
    const names = node.runtimeNames ?? [];
    if (names.length === 0) {
        rejected.push({ nodeId: node.id, reason: 'No runnable test method name found for selection.' });
        return;
    }

    const key = `${node.appName}::${node.moduleDotted}::${node.className}`;
    let batch = batches.get(key);
    if (!batch) {
        batch = {
            app: node.appName,
            module: node.moduleDotted,
            caseName: node.className,
            rootId: node.id,
            runtimeNames: [],
            leafIds: [],
        };
        batches.set(key, batch);
    }
    for (const rn of names) {
        if (!batch.runtimeNames.includes(rn)) {
            batch.runtimeNames.push(rn);
        }
    }
    collectLeafIds(node, excludeIds, batch.leafIds);
}

function planModuleNode(
    node: PlanNode,
    excludeIds: ReadonlySet<string>,
    version: FrappeMajorVersion,
    invocations: PlannedInvocation[],
    batches: Map<string, PendingMethodBatch>,
    rejected: RejectedSelection[],
): void {
    const files = collectFileChildren(node, excludeIds);
    if (files.length === 0) {
        return;
    }
    if (isPureNonTableDocTypeModule(node, files) && node.moduleDefName) {
        const leafIds: string[] = [];
        collectLeafIds(node, excludeIds, leafIds);
        invocations.push({
            selector: { kind: RunSelectorKind.ModuleDef, app: node.appName, moduleDef: node.moduleDefName },
            leafIds,
            rootId: node.id,
            label: `${node.appName} › ${node.moduleDefName}`,
        });
        return;
    }

    const modulePaths = files
        .map((f) => f.moduleDotted)
        .filter((m): m is string => typeof m === 'string' && m.length > 0);
    if (version >= FrappeMajorVersion.V16 && modulePaths.length > 1) {
        const leafIds: string[] = [];
        collectLeafIds(node, excludeIds, leafIds);
        invocations.push({
            selector: { kind: RunSelectorKind.ModuleList, app: node.appName, modules: modulePaths },
            leafIds,
            rootId: node.id,
            label: `${node.appName} (${modulePaths.length} test modules)`,
        });
        return;
    }

    for (const file of files) {
        planNode(file, excludeIds, version, invocations, batches, rejected);
    }
}

function planNode(
    node: PlanNode,
    excludeIds: ReadonlySet<string>,
    version: FrappeMajorVersion,
    invocations: PlannedInvocation[],
    batches: Map<string, PendingMethodBatch>,
    rejected: RejectedSelection[],
): void {
    if (excludeIds.has(node.id)) {
        return;
    }

    if (hasExcludedDescendant(node, excludeIds)) {
        for (const child of node.children) {
            planNode(child, excludeIds, version, invocations, batches, rejected);
        }
        return;
    }

    switch (node.kind) {
        case TestNodeKind.App: {
            const leafIds: string[] = [];
            collectLeafIds(node, excludeIds, leafIds);
            if (leafIds.length > 0) {
                invocations.push({
                    selector: { kind: RunSelectorKind.App, app: node.appName },
                    leafIds,
                    rootId: node.id,
                    label: `App: ${node.appName}`,
                });
            }
            return;
        }
        case TestNodeKind.Module:
            planModuleNode(node, excludeIds, version, invocations, batches, rejected);
            return;
        case TestNodeKind.File: {
            if (!node.moduleDotted) {
                return;
            }
            const leafIds: string[] = [];
            collectLeafIds(node, excludeIds, leafIds);
            if (leafIds.length > 0) {
                invocations.push({
                    selector: { kind: RunSelectorKind.Module, app: node.appName, module: node.moduleDotted },
                    leafIds,
                    rootId: node.id,
                    label: node.moduleDotted,
                });
            }
            return;
        }
        case TestNodeKind.Class: {
            if (!node.moduleDotted || !node.className) {
                return;
            }
            const leafIds: string[] = [];
            collectLeafIds(node, excludeIds, leafIds);
            if (leafIds.length > 0) {
                invocations.push({
                    selector: {
                        kind: RunSelectorKind.Case,
                        app: node.appName,
                        module: node.moduleDotted,
                        caseName: node.className,
                    },
                    leafIds,
                    rootId: node.id,
                    label: `${node.moduleDotted}::${node.className}`,
                });
            }
            return;
        }
        case TestNodeKind.Method:
        case TestNodeKind.Case:
            addMethodToBatch(node, excludeIds, batches, rejected);
            return;
    }
}

export function planTestRun(
    roots: readonly PlanNode[],
    includeIds: readonly string[] | undefined,
    excludeIds: ReadonlySet<string>,
    frappeMajorVersion: FrappeMajorVersion,
): TestRunPlan {
    const parentById = new Map<string, string>();
    const nodeById = new Map<string, PlanNode>();
    indexTree(roots, parentById, nodeById);

    const targets = deduplicateIncludes(roots, includeIds, parentById, nodeById);
    const invocations: PlannedInvocation[] = [];
    const batches = new Map<string, PendingMethodBatch>();
    const rejected: RejectedSelection[] = [];

    for (const target of targets) {
        planNode(target, excludeIds, frappeMajorVersion, invocations, batches, rejected);
    }

    for (const batch of batches.values()) {
        invocations.push({
            selector: {
                kind: RunSelectorKind.Case,
                app: batch.app,
                module: batch.module,
                caseName: batch.caseName,
                tests: batch.runtimeNames,
            },
            leafIds: batch.leafIds,
            rootId: batch.rootId,
            label: `${batch.module}::${batch.caseName} (${batch.runtimeNames.join(', ')})`,
        });
    }

    return { invocations, rejected };
}

export function buildRunTestsArgv(options: BuildArgvOptions): string[] {
    const args: string[] = ['--site', options.site];
    if (options.verbose) {
        args.push('--verbose');
    }
    args.push('run-tests');

    const sel = options.selector;
    switch (sel.kind) {
        case RunSelectorKind.All:
            break;
        case RunSelectorKind.App:
            args.push('--app', sel.app);
            break;
        case RunSelectorKind.ModuleDef:
            args.push('--app', sel.app, '--module-def', sel.moduleDef);
            break;
        case RunSelectorKind.ModuleList:
            args.push('--app', sel.app);
            if (options.moduleListFilePath) {
                args.push('--module-list-path', options.moduleListFilePath);
            }
            break;
        case RunSelectorKind.Module:
            args.push('--app', sel.app, '--module', sel.module);
            break;
        case RunSelectorKind.Case:
            args.push('--app', sel.app, '--module', sel.module, '--case', sel.caseName);
            for (const testName of sel.tests ?? []) {
                args.push('--test', testName);
            }
            break;
    }

    if (options.junitXmlPath) {
        args.push('--junit-xml-output', options.junitXmlPath);
    }
    return args;
}

export function describeSelectorArgs(selector: RunTestsSelector): string {
    switch (selector.kind) {
        case RunSelectorKind.All:
            return 'all apps';
        case RunSelectorKind.App:
            return `--app ${selector.app}`;
        case RunSelectorKind.ModuleDef:
            return `--app ${selector.app} --module-def "${selector.moduleDef}"`;
        case RunSelectorKind.ModuleList:
            return `--app ${selector.app} --module-list-path (${selector.modules.length} modules)`;
        case RunSelectorKind.Module:
            return `--module ${selector.module}`;
        case RunSelectorKind.Case: {
            const testPart = selector.tests?.length ? ` --test ${selector.tests.join(' --test ')}` : '';
            return `--module ${selector.module} --case ${selector.caseName}${testPart}`;
        }
    }
}
