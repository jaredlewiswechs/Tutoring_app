/**
 * BILL Learning App — main chat application logic.
 */
const BILLApp = {
    studentId: null,
    subject: null,
    curriculum: null,
    sending: false,

    async init(session) {
        this.studentId = session.studentId;
        this.subject = session.subject;

        // Load curriculum for progress display
        await this._loadCurriculum();

        // Set up UI
        document.getElementById('student-display-name').textContent = session.name;
        CMFKGauge.reset();

        // Show initial message
        ChatMessage.add('assistant', session.initialResponse);

        // Update progress
        ProgressTracker.update(session.progress, this.curriculum, this.subject);

        // Set up event listeners
        this._setupInputHandlers();

        // Focus input
        document.getElementById('chat-input').focus();
    },

    async _loadCurriculum() {
        try {
            const res = await fetch('/static/curriculum.json');
            // If frontend doesn't have it, load from state
            if (!res.ok) throw new Error('not found');
            this.curriculum = await res.json();
        } catch {
            // Fallback: fetch from backend state
            try {
                const res = await fetch(`/api/state/${this.studentId}`);
                if (res.ok) {
                    // We'll just use progress data directly
                    this.curriculum = null;
                }
            } catch {
                this.curriculum = null;
            }
        }
    },

    _setupInputHandlers() {
        const input = document.getElementById('chat-input');
        const sendBtn = document.getElementById('btn-send');
        const resetBtn = document.getElementById('btn-reset');

        // Enable/disable send button
        input.addEventListener('input', () => {
            sendBtn.disabled = input.value.trim().length === 0 || this.sending;
            // Auto-resize textarea
            input.style.height = 'auto';
            input.style.height = Math.min(input.scrollHeight, 120) + 'px';
        });

        // Send on Enter (Shift+Enter for newline)
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                if (input.value.trim() && !this.sending) {
                    this._sendMessage();
                }
            }
        });

        sendBtn.addEventListener('click', () => {
            if (input.value.trim() && !this.sending) {
                this._sendMessage();
            }
        });

        resetBtn.addEventListener('click', () => this._resetStudent());
    },

    async _sendMessage() {
        const input = document.getElementById('chat-input');
        const sendBtn = document.getElementById('btn-send');
        const message = input.value.trim();
        if (!message) return;

        this.sending = true;
        sendBtn.disabled = true;

        // Show user message
        ChatMessage.add('user', message);
        input.value = '';
        input.style.height = 'auto';

        // Show typing indicator
        ChatMessage.showTyping();

        try {
            const res = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    student_id: this.studentId,
                    message: message,
                }),
            });

            ChatMessage.removeTyping();

            if (!res.ok) throw new Error('Chat request failed');

            const data = await res.json();

            // Update CMFK gauge
            if (data.cmfk) {
                CMFKGauge.update(data.cmfk);
                CMFKGauge.updateStrategy(data.strategy);
            }

            // Show topic advance card if applicable
            if (data.topic_advanced) {
                ChatMessage.showTopicAdvance(data.topic);
            }

            // Show assistant response
            ChatMessage.add('assistant', data.response);

            // Update progress
            ProgressTracker.update(data.progress, this.curriculum, this.subject);

        } catch (err) {
            ChatMessage.removeTyping();
            console.error('Chat error:', err);
            ChatMessage.add('assistant',
                "I'm having trouble connecting right now. Make sure Ollama is running with Gemma 4. " +
                "Try: `ollama serve` in your terminal."
            );
        }

        this.sending = false;
        sendBtn.disabled = false;
        input.focus();
    },

    async _resetStudent() {
        if (!confirm('Reset all progress? This cannot be undone.')) return;

        try {
            const res = await fetch(`/api/reset/${this.studentId}`, { method: 'POST' });
            if (res.ok) {
                // Reload the page to go back to onboarding
                window.location.reload();
            }
        } catch (err) {
            console.error('Reset error:', err);
        }
    }
};
