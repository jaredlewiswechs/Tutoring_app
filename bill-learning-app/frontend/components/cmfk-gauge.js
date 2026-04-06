/**
 * CMFK Gauge — updates the 4-bar cognitive state visualization.
 */
const CMFKGauge = {
    update(cmfk) {
        if (!cmfk || cmfk.c === -1) return;

        const bars = [
            { id: 'gauge-c', valId: 'gauge-c-val', value: cmfk.c },
            { id: 'gauge-m', valId: 'gauge-m-val', value: cmfk.m },
            { id: 'gauge-f', valId: 'gauge-f-val', value: cmfk.f },
            { id: 'gauge-k', valId: 'gauge-k-val', value: cmfk.k },
        ];

        bars.forEach(({ id, valId, value }) => {
            const bar = document.getElementById(id);
            const valEl = document.getElementById(valId);
            if (bar && valEl) {
                bar.style.width = `${Math.round(value * 100)}%`;
                valEl.textContent = value.toFixed(2);
            }
        });
    },

    updateStrategy(strategyName) {
        const el = document.getElementById('strategy-label');
        if (!el) return;

        const labels = {
            'acknowledge': 'Redirecting to topic',
            'correct_misconception_gentle': 'Correcting misconception (gentle)',
            'correct_misconception_direct': 'Correcting misconception (direct)',
            'simplify_and_scaffold': 'Simplifying & scaffolding',
            'encourage_and_reinforce': 'Encouraging & reinforcing',
            'advance': 'Ready to advance!',
            'deepen': 'Deepening understanding',
        };

        el.textContent = labels[strategyName] || strategyName;
    },

    reset() {
        ['gauge-c', 'gauge-m', 'gauge-f', 'gauge-k'].forEach(id => {
            const bar = document.getElementById(id);
            if (bar) bar.style.width = '0%';
        });
        ['gauge-c-val', 'gauge-m-val', 'gauge-f-val', 'gauge-k-val'].forEach(id => {
            const el = document.getElementById(id);
            if (el) el.textContent = '—';
        });
        const strat = document.getElementById('strategy-label');
        if (strat) strat.textContent = 'Waiting for input...';
    }
};
