import React, { useRef } from 'react';

export interface TabDescriptor<TTab extends string = string> {
    readonly id: TTab;
    readonly label: string;
    readonly badge?: number;
    readonly badgeWarn?: boolean;
}

export function TabBar<TTab extends string>({
    tabs,
    activeTab,
    onSelect,
    ariaLabel = 'View Sections',
    tabIdPrefix = 'tab-',
    panelIdPrefix = 'panel-',
}: {
    tabs: readonly TabDescriptor<TTab>[];
    activeTab: TTab;
    onSelect: (tab: TTab) => void;
    ariaLabel?: string;
    tabIdPrefix?: string;
    panelIdPrefix?: string;
}) {
    const refs = useRef<Array<HTMLButtonElement | null>>([]);

    const handleKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>, idx: number) => {
        let nextIdx = -1;
        switch (e.key) {
            case 'ArrowRight':
                nextIdx = (idx + 1) % tabs.length;
                break;
            case 'ArrowLeft':
                nextIdx = (idx - 1 + tabs.length) % tabs.length;
                break;
            case 'Home':
                nextIdx = 0;
                break;
            case 'End':
                nextIdx = tabs.length - 1;
                break;
            default:
                return;
        }
        e.preventDefault();
        onSelect(tabs[nextIdx].id);
        refs.current[nextIdx]?.focus();
    };

    return (
        <div className="fb-tabs" role="tablist" aria-label={ariaLabel}>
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
                        id={`${tabIdPrefix}${tab.id}`}
                        className="fb-tab"
                        tabIndex={selected ? 0 : -1}
                        aria-selected={selected}
                        aria-controls={`${panelIdPrefix}${tab.id}`}
                        data-tab={tab.id}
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
