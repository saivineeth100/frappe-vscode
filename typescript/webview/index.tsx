import './webpackBootstrap';
import React, { lazy, Suspense } from 'react';
import { createRoot } from 'react-dom/client';
import { WebviewKind } from '../src/views/webview_kind';
import { ViewErrorBoundary, ViewLoadingSkeleton } from './shared/UiPrimitives';
import { getVsCodeApi } from './shared/vscode';

const BenchDashboardShell = lazy(
    () => import(/* webpackChunkName: "view-bench-dashboard" */ './bench-dashboard/BenchDashboardShell'),
);
const DocTypeInspectorShell = lazy(
    () => import(/* webpackChunkName: "view-doctype-inspector" */ './doctype-inspector/DocTypeInspectorShell'),
);
const DocTypeGraphShell = lazy(
    () => import(/* webpackChunkName: "view-doctype-graph" */ './doctype-graph/DocTypeGraphShell'),
);
const SiteWorkbenchShell = lazy(
    () => import(/* webpackChunkName: "view-site-workbench" */ './site-workbench/SiteWorkbenchShell'),
);

function renderActiveView(viewKind: string | undefined): React.ReactNode {
    const vscodeApi = getVsCodeApi();
    switch (viewKind) {
        case WebviewKind.BenchDashboard:
            return <BenchDashboardShell vscode={vscodeApi as never} />;
        case WebviewKind.DocTypeInspector:
            return <DocTypeInspectorShell vscode={vscodeApi as never} />;
        case WebviewKind.DocTypeGraph:
            return <DocTypeGraphShell vscode={vscodeApi as never} />;
        case WebviewKind.SiteWorkbench:
            return <SiteWorkbenchShell vscode={vscodeApi as never} />;
        default:
            return (
                <div className="fb-main">
                    <div className="fb-banner fb-banner-error" role="alert">
                        <span>Unknown Frappe webview view kind: {viewKind ?? '(unset)'}</span>
                    </div>
                </div>
            );
    }
}

const container = document.getElementById('root');
if (container) {
    const viewKind = container.dataset.view;
    createRoot(container).render(
        <ViewErrorBoundary>
            <Suspense fallback={<ViewLoadingSkeleton label="Loading workspace…" />}>
                {renderActiveView(viewKind)}
            </Suspense>
        </ViewErrorBoundary>,
    );
}
