/**
 * Chat Message — renders messages in the chat area.
 */
const ChatMessage = {
    /**
     * Add a message to the chat container.
     * @param {'assistant'|'user'} role
     * @param {string} content
     */
    add(role, content) {
        const container = document.getElementById('chat-messages');
        if (!container) return;

        const msg = document.createElement('div');
        msg.className = `message ${role}`;

        if (role === 'assistant') {
            const avatar = document.createElement('div');
            avatar.className = 'message-avatar';
            avatar.textContent = 'BILL';
            msg.appendChild(avatar);
        }

        const body = document.createElement('div');
        body.className = 'message-body';
        body.innerHTML = this._formatContent(content);
        msg.appendChild(body);

        container.appendChild(msg);
        container.scrollTop = container.scrollHeight;
    },

    /**
     * Show a typing indicator.
     * @returns {HTMLElement} the indicator element (to remove later)
     */
    showTyping() {
        const container = document.getElementById('chat-messages');
        if (!container) return null;

        const msg = document.createElement('div');
        msg.className = 'message assistant';
        msg.id = 'typing-indicator';

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = 'BILL';
        msg.appendChild(avatar);

        const dots = document.createElement('div');
        dots.className = 'typing-indicator';
        dots.innerHTML = '<span></span><span></span><span></span>';
        msg.appendChild(dots);

        container.appendChild(msg);
        container.scrollTop = container.scrollHeight;
        return msg;
    },

    removeTyping() {
        const el = document.getElementById('typing-indicator');
        if (el) el.remove();
    },

    /**
     * Show a topic advance card.
     */
    showTopicAdvance(topicName) {
        const container = document.getElementById('chat-messages');
        if (!container) return;

        const card = document.createElement('div');
        card.className = 'topic-advance-card';
        card.innerHTML = `<h3>Topic Mastered!</h3><p>Moving on to: ${this._escapeHtml(topicName)}</p>`;
        container.appendChild(card);
        container.scrollTop = container.scrollHeight;
    },

    /**
     * Clear all messages.
     */
    clear() {
        const container = document.getElementById('chat-messages');
        if (container) container.innerHTML = '';
    },

    /**
     * Format message content: markdown-lite (bold, code, code blocks, paragraphs).
     */
    _formatContent(text) {
        // Escape HTML first
        let html = this._escapeHtml(text);

        // Code blocks (```)
        html = html.replace(/```(\w*)\n?([\s\S]*?)```/g, (_, lang, code) => {
            return `<pre><code>${code.trim()}</code></pre>`;
        });

        // Inline code
        html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

        // Bold (**text**)
        html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

        // Italic (*text*)
        html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');

        // Numbered lists
        html = html.replace(/^(\d+)\.\s+(.+)$/gm, '<li>$2</li>');
        html = html.replace(/(<li>[\s\S]*?<\/li>)/g, '<ol>$1</ol>');
        // Clean up nested ol tags
        html = html.replace(/<\/ol>\s*<ol>/g, '');

        // Paragraphs (double newline)
        html = html.replace(/\n\n/g, '</p><p>');
        html = html.replace(/\n/g, '<br>');
        html = `<p>${html}</p>`;

        // Clean up empty paragraphs
        html = html.replace(/<p>\s*<\/p>/g, '');

        return html;
    },

    _escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
};
