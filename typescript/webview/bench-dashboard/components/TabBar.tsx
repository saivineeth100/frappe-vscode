import React, { useRef } from 'react';
import type { DashboardTabId } from '../../../src/views/bench_dashboard/protocol';

export interface TabDescriptor {
    readonly id: DashboardTabId;
    readonly label: string;
    readonly badge?: number;
    readonly badgeWarn?: boolean;
}

export function TabBar({
    tabs,
    activeTab,
    onSelect,
}: {
    tabs: readonly TabDescriptor[];
    activeTab: DashboardTabId;
    onSelect: (tab: DashboardTabId) => void;
}) {
    const refs = useRef<Array<HTMLButtonElement | null>>([]);

    const handleKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>, idx: number) => {
        let nextIdx = -1;
        if (e.key === 'ArrowRight') {
            nextIdx = (idx + 1) % tabs.length;
        } else if (e.key === 'ArrowLeft') {
            nextIdx = (idx - 1 + tabs.length) % tabs.length;
        } else if (e.key === 'Home') {
            nextIdx = 0;
        } else if (e.key === 'End') {
            nextIdx = tabs.length - 1;
        }
        if (nextIdx >= 0) {
            e.preventDefault();
            onSelect(tabs[nextIdx].id);
            refs.current[nextIdx]?.focus();
        }
    };

    return (
        <div className="fb-tabs" role="tablist" aria-label="Bench Dashboard Sections">
            {tabs.map((tab, idx) => {
                const selected = tab.id === activeTab;
                return (
                    <button
                        key={tab.id}
                        ref={(el) => {
                            refs.current[idx] = el;
                        }}
                        type="button"
                        role="tab"
                        id={`tab-${tab.id}`}
                        className="fb-tab"
                        tabIndex={selected ? 0 : -1}
                        aria-selected={selected}
                        aria-controls={`panel-${tab.id}`}
                        onClick={() => onSelect(tab.id)}
                        onKeyDown={(e) => handleKeyDown(e, idx)}
                    >
                        <span>{tab.label}</span>
                        {tab.badge !== undefined && tab.badge > 0 ? (
                            <span className={`fb-tab-count ${tab.badgeWarn ? 'fb-tab-count-warn' : ''}`}>
                                {tab.badge}
                            </span>
                        ) : null}
                    </button>
                );
            })}
        </div>
    );
}
