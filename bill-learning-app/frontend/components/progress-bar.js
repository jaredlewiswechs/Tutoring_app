/**
 * Progress Bar — updates the topic progress visualization.
 */
const ProgressTracker = {
    update(progress, curriculum, subject) {
        if (!progress) return;

        // Module name
        const moduleEl = document.getElementById('progress-module');
        if (moduleEl) moduleEl.textContent = progress.module_name;

        // Progress bar
        const bar = document.getElementById('progress-bar');
        if (bar) bar.style.width = `${progress.percentage}%`;

        // Progress text
        const text = document.getElementById('progress-text');
        if (text) text.textContent = `${progress.completed_count} / ${progress.total_topics} topics`;

        // Topic header
        const topicLabel = document.getElementById('current-topic-label');
        if (topicLabel) {
            const topicName = this._getTopicName(progress.current_topic, curriculum, subject);
            topicLabel.textContent = topicName || progress.current_topic;
        }

        // Topic list
        this._renderTopicList(progress, curriculum, subject);
    },

    _getTopicName(topicId, curriculum, subject) {
        if (!curriculum || !subject) return topicId;
        const moduleKey = subject === 'math' ? 'algebra_1' : 'fundamentals';
        const mod = curriculum[subject]?.[moduleKey];
        if (!mod) return topicId;
        const topic = mod.topics.find(t => t.id === topicId);
        return topic ? topic.name : topicId;
    },

    _renderTopicList(progress, curriculum, subject) {
        const container = document.getElementById('topic-list');
        if (!container || !curriculum || !subject) return;

        const moduleKey = subject === 'math' ? 'algebra_1' : 'fundamentals';
        const mod = curriculum[subject]?.[moduleKey];
        if (!mod) return;

        container.innerHTML = '';
        mod.topics.forEach(topic => {
            const div = document.createElement('div');
            div.className = 'topic-item';
            if (progress.completed_topics.includes(topic.id)) {
                div.classList.add('completed');
                div.textContent = `\u2713 ${topic.name}`;
            } else if (topic.id === progress.current_topic) {
                div.classList.add('current');
                div.textContent = `\u25B6 ${topic.name}`;
            } else {
                div.textContent = topic.name;
            }
            container.appendChild(div);
        });
    }
};
