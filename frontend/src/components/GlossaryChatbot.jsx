import { useEffect, useRef, useState } from 'react';
import { askGlossary } from '../api/glossaryApi';
import './GlossaryChatbot.css';

const SUGGESTED_QUESTIONS = ['기각이란?', '각하란?', '민사와 형사의 차이'];

function toHistoryPayload(messages) {
  return messages
    .filter((msg) => (msg.role === 'user' && msg.text) || (msg.role === 'bot' && msg.kind === 'answer'))
    .map((msg) =>
      msg.role === 'user'
        ? { role: 'user', content: msg.text }
        : {
            role: 'assistant',
            content: JSON.stringify({
              is_legal_term: msg.isLegalTerm,
              term: msg.term,
              definition: msg.definition,
              example: msg.example,
            }),
          }
    );
}

function RobotIcon({ size = 24 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="4" y="8" width="16" height="12" rx="3" stroke="currentColor" strokeWidth="1.6" />
      <circle cx="9" cy="14" r="1.4" fill="currentColor" />
      <circle cx="15" cy="14" r="1.4" fill="currentColor" />
      <path d="M12 8V4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      <circle cx="12" cy="3" r="1.2" fill="currentColor" />
      <path d="M2 13h2M20 13h2" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

export default function GlossaryChatbot() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([{ role: 'bot', kind: 'greeting' }]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (!isOpen) return;
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isOpen]);

  const handleToggle = () => {
    setIsOpen((prev) => !prev);
  };

  const sendQuestion = (question) => {
    const trimmed = question.trim();
    if (!trimmed || isLoading) return;

    const history = toHistoryPayload(messages);

    setMessages((prev) => [...prev, { role: 'user', text: trimmed }]);
    setInputValue('');
    setIsLoading(true);

    askGlossary(trimmed, history)
      .then((data) => {
        setMessages((prev) => [
          ...prev,
          {
            role: 'bot',
            kind: 'answer',
            isLegalTerm: data.is_legal_term,
            term: data.term,
            definition: data.definition,
            example: data.example,
          },
        ]);
      })
      .catch((err) => {
        console.error('용어 질의 실패:', err);
        setMessages((prev) => [...prev, { role: 'bot', kind: 'error' }]);
      })
      .finally(() => setIsLoading(false));
  };

  const handleSend = () => sendQuestion(inputValue);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.nativeEvent.isComposing) handleSend();
  };

  return (
    <div className="glossary-chatbot">
      {isOpen && (
        <div className="glossary-panel">
          <div className="glossary-panel-header">
            <span className="glossary-panel-title">
              <RobotIcon size={20} />
              법률용어 도우미
            </span>
            <button className="glossary-panel-close" onClick={handleToggle} aria-label="닫기">
              ✕
            </button>
          </div>

          <div className="glossary-panel-body">
            {messages.map((msg, idx) => (
              <div key={idx} className={`glossary-msg glossary-msg-${msg.role}`}>
                {msg.role === 'user' && <div className="glossary-bubble-user">{msg.text}</div>}

                {msg.role === 'bot' && msg.kind === 'greeting' && (
                  <>
                    <div className="glossary-bubble-bot">
                      법률용어를 쉽게 풀어드릴게요.
                      <br />
                      궁금한 단어를 물어보세요.
                    </div>
                    <div className="glossary-suggestions">
                      <p className="glossary-suggestions-label">이런 질문을 해보세요</p>
                      {SUGGESTED_QUESTIONS.map((q) => (
                        <button key={q} className="glossary-chip" onClick={() => sendQuestion(q)}>
                          {q}
                        </button>
                      ))}
                    </div>
                  </>
                )}

                {msg.role === 'bot' && msg.kind === 'answer' && msg.isLegalTerm && (
                  <div className="glossary-answer-card">
                    <p className="glossary-answer-term">{msg.term}</p>
                    <p className="glossary-answer-definition">{msg.definition}</p>
                    <p className="glossary-answer-example-label">쉬운 예시</p>
                    <p className="glossary-answer-example">{msg.example}</p>
                    <p className="glossary-answer-disclaimer">AI가 생성한 설명이에요, 참고용으로 확인해주세요.</p>
                  </div>
                )}

                {msg.role === 'bot' && msg.kind === 'answer' && !msg.isLegalTerm && (
                  <div className="glossary-bubble-bot">{msg.definition}</div>
                )}

                {msg.role === 'bot' && msg.kind === 'error' && (
                  <div className="glossary-bubble-bot glossary-bubble-error">
                    답변을 불러오지 못했어요. 잠시 후 다시 시도해주세요.
                  </div>
                )}
              </div>
            ))}

            {isLoading && (
              <div className="glossary-msg glossary-msg-bot">
                <div className="glossary-bubble-bot glossary-typing">
                  <span />
                  <span />
                  <span />
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          <div className="glossary-panel-input">
            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={isLoading}
            />
            <button onClick={handleSend} disabled={isLoading || !inputValue.trim()} aria-label="전송">
              ➤
            </button>
          </div>
        </div>
      )}

      <div className="glossary-fab-row">
        {!isOpen && (
          <button className="glossary-fab-label" onClick={handleToggle}>
            모르는 법률용어, 물어보세요!
          </button>
        )}
        <button className="glossary-fab" onClick={handleToggle} aria-label={isOpen ? '법률용어 도우미 닫기' : '법률용어 도우미 열기'}>
          <RobotIcon size={28} />
        </button>
      </div>
    </div>
  );
}
