import { useEffect, useId, useRef, useState } from 'react';
import {
  Cpu,
  MessageSquare,
  RotateCcw,
  Send,
  X,
} from 'lucide-react';
import type { ChatMessage } from '../types/hardware';

interface FloatingChatWidgetProps {
  isOpen: boolean;
  onOpen: () => void;
  onClose: () => void;
  messages: ChatMessage[];
  isLoading: boolean;
  onSendMessage: (text: string) => void;
  onClearMessages: () => void;
  onSendCurrentBuild?: () => void;
  hasSelectedParts: boolean;
  elevateOnMobile: boolean;
}

const QUICK_PROMPTS = [
  'Qual o prazo de garantia das peças?',
  'Posso devolver uma peça lacrada?',
  'PC completo ganha algum brinde?',
];

export function FloatingChatWidget({
  isOpen,
  onOpen,
  onClose,
  messages,
  isLoading,
  onSendMessage,
  onClearMessages,
  onSendCurrentBuild,
  hasSelectedParts,
  elevateOnMobile,
}: FloatingChatWidgetProps) {
  const [draft, setDraft] = useState('');
  const dialogId = useId();
  const titleId = useId();
  const inputId = useId();

  const dialogRef = useRef<HTMLDialogElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);

  const hasUserMessages = messages.some((m) => m.role === 'user');

  // Sincroniza o elemento <dialog> nativo não-modal mantendo o restante da página interativo
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (isOpen) {
      if (!dialog.open) {
        dialog.show();
      }
      requestAnimationFrame(() => {
        textareaRef.current?.focus();
      });
    } else if (dialog.open) {
      dialog.close();
    }
  }, [isOpen]);

  // Rola suavemente até a última mensagem (respeitando preferência de movimento reduzido)
  useEffect(() => {
    if (!isOpen) return;
    const container = messagesContainerRef.current;
    if (!container) return;

    const prefersReducedMotion =
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    container.scrollTo({
      top: container.scrollHeight,
      behavior: prefersReducedMotion ? 'auto' : 'smooth',
    });
  }, [messages, isLoading, isOpen]);

  const handleClosePanel = () => {
    onClose();
    requestAnimationFrame(() => {
      triggerRef.current?.focus();
    });
  };

  const handleDialogKeyDown = (
    event: React.KeyboardEvent<HTMLDialogElement>
  ) => {
    if (event.key === 'Escape') {
      event.preventDefault();
      handleClosePanel();
    }
  };

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = draft.trim();
    if (!trimmed || isLoading) return;

    onSendMessage(trimmed);
    setDraft('');
  };

  const handleTextareaKeyDown = (
    event: React.KeyboardEvent<HTMLTextAreaElement>
  ) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();

      // Impede envio prematuro durante composição IME
      if (event.nativeEvent.isComposing || event.keyCode === 229) {
        return;
      }

      event.currentTarget.form?.requestSubmit();
    }
  };

  return (
    <>
      {!isOpen && (
        <button
          ref={triggerRef}
          type="button"
          onClick={onOpen}
          aria-label="Abrir assistente de hardware"
          aria-expanded={isOpen}
          aria-controls={dialogId}
          className={`fixed right-4 sm:right-6 z-40 inline-flex items-center gap-2.5 min-h-[48px] pl-2.5 pr-4 rounded-full bg-[var(--card)] border border-[var(--border-strong)] text-[var(--ink)] shadow-[0_14px_36px_rgba(0,0,0,0.5)] hover:bg-[var(--card-hover)] hover:border-[var(--action)] cursor-pointer transition-all ${
            elevateOnMobile ? 'bottom-24 lg:bottom-6' : 'bottom-5 sm:bottom-6'
          }`}
        >
          <span
            className="w-8 h-8 rounded-full bg-[var(--action)] text-[var(--action-ink)] inline-flex items-center justify-center shrink-0"
            aria-hidden="true"
          >
            <MessageSquare size={16} />
          </span>
          <span className="text-[14px] font-medium tracking-[-0.01em]">
            Assistente
          </span>
        </button>
      )}

      <dialog
        id={dialogId}
        ref={dialogRef}
        aria-labelledby={titleId}
        onClose={onClose}
        onKeyDown={handleDialogKeyDown}
        className={`hw-chat-dialog ${
          elevateOnMobile ? 'hw-chat-dialog--above-bar' : ''
        }`}
      >
        {/* Cabeçalho */}
        <header className="px-4 py-3.5 bg-[var(--g-alt)] border-b border-[var(--border)] flex items-center justify-between gap-3 shrink-0">
          <div className="flex items-center gap-2.5 min-w-0">
            <span
              className="w-8 h-8 rounded-[8px] bg-[var(--stage)] border border-[var(--border-strong)] text-[var(--ink)] inline-flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <MessageSquare size={15} />
            </span>
            <div className="min-w-0">
              <h2
                id={titleId}
                className="m-0 text-[15px] font-medium text-[var(--ink)] truncate"
              >
                Assistente HardwareSet
              </h2>
              <p className="m-0 text-[12px] text-[var(--muted)] truncate">
                Dúvidas, garantia e análise de setup
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1 shrink-0">
            {hasUserMessages && (
              <button
                type="button"
                onClick={onClearMessages}
                disabled={isLoading}
                aria-label="Limpar conversa"
                title="Nova conversa"
                className="w-9 h-9 rounded-[8px] inline-flex items-center justify-center text-[var(--muted)] hover:text-[var(--ink)] hover:bg-[var(--stage)] bg-transparent border-0 cursor-pointer transition-colors disabled:opacity-45 disabled:cursor-not-allowed"
              >
                <RotateCcw size={15} aria-hidden="true" />
              </button>
            )}

            <button
              type="button"
              onClick={handleClosePanel}
              aria-label="Fechar assistente"
              title="Fechar"
              className="w-9 h-9 rounded-[8px] inline-flex items-center justify-center text-[var(--muted)] hover:text-[var(--ink)] hover:bg-[var(--stage)] bg-transparent border-0 cursor-pointer transition-colors"
            >
              <X size={17} aria-hidden="true" />
            </button>
          </div>
        </header>

        {/* Área de Mensagens */}
        <div
          ref={messagesContainerRef}
          role="log"
          aria-live="polite"
          aria-relevant="additions text"
          className="hw-chat-messages flex-1 overflow-y-auto px-4 py-4 space-y-3 bg-[var(--card)]"
        >
          {messages.map((msg) => {
            const isUser = msg.role === 'user';
            return (
              <div
                key={msg.id}
                className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`rounded-[14px] px-3.5 py-2.5 text-[14px] leading-relaxed whitespace-pre-wrap break-words ${
                    isUser
                      ? 'max-w-[85%] bg-[var(--action)] text-[var(--action-ink)] rounded-br-[4px] font-medium'
                      : msg.isError
                      ? 'max-w-[88%] bg-[var(--stage)] border border-[var(--border-strong)] text-[var(--ink)] rounded-bl-[4px]'
                      : 'max-w-[88%] bg-[var(--stage)] border border-[var(--border)] text-[var(--c-text)] rounded-bl-[4px]'
                  }`}
                >
                  {msg.isBuildReview && (
                    <span className="inline-flex items-center gap-1.5 text-[11px] font-mono uppercase tracking-wider opacity-75 mb-1 block">
                      <Cpu size={12} aria-hidden="true" />
                      <span>Configuração enviada</span>
                    </span>
                  )}
                  {msg.content}
                </div>
              </div>
            );
          })}

          {!hasUserMessages && !isLoading && (
            <div className="pt-2 space-y-2">
              <p className="m-0 text-[12px] text-[var(--muted)]">
                Perguntas rápidas:
              </p>
              <div className="flex flex-wrap gap-2">
                {QUICK_PROMPTS.map((promptText) => (
                  <button
                    key={promptText}
                    type="button"
                    onClick={() => onSendMessage(promptText)}
                    className="text-left text-[12px] text-[var(--c-text)] bg-[var(--g-alt)] border border-[var(--border)] hover:border-[var(--border-strong)] hover:text-[var(--ink)] rounded-[8px] px-3 py-1.5 cursor-pointer transition-colors"
                  >
                    {promptText}
                  </button>
                ))}

                {hasSelectedParts && onSendCurrentBuild && (
                  <button
                    type="button"
                    onClick={onSendCurrentBuild}
                    className="text-left text-[12px] font-medium text-[var(--ink)] bg-[var(--stage)] border border-[var(--border-strong)] hover:border-[var(--action)] rounded-[8px] px-3 py-1.5 inline-flex items-center gap-1.5 cursor-pointer transition-colors"
                  >
                    <Cpu size={13} aria-hidden="true" />
                    <span>Avaliar meu setup atual</span>
                  </button>
                )}
              </div>
            </div>
          )}

          {isLoading && (
            <div className="flex justify-start">
              <div
                aria-label="Assistente analisando"
                className="bg-[var(--stage)] border border-[var(--border)] text-[var(--muted)] rounded-[14px] rounded-bl-[4px] px-3.5 py-2.5 text-[13px] inline-flex items-center gap-2"
              >
                <span className="inline-flex gap-1" aria-hidden="true">
                  <span className="w-1.5 h-1.5 rounded-full bg-[var(--action)] animate-pulse" />
                  <span className="w-1.5 h-1.5 rounded-full bg-[var(--action)] animate-pulse" />
                  <span className="w-1.5 h-1.5 rounded-full bg-[var(--action)] animate-pulse" />
                </span>
                <span>Analisando sua pergunta...</span>
              </div>
            </div>
          )}
        </div>

        {/* Formulário de Envio */}
        <form
          onSubmit={handleSubmit}
          className="p-3 border-t border-[var(--border)] bg-[var(--g-alt)] shrink-0"
        >
          <label htmlFor={inputId} className="sr-only">
            Mensagem para o assistente
          </label>
          <div className="flex items-end gap-2">
            <textarea
              id={inputId}
              ref={textareaRef}
              rows={2}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={handleTextareaKeyDown}
              placeholder="Pergunte sobre garantia, devolução ou FPS..."
              className="flex-1 resize-none rounded-[8px] bg-[var(--card)] border border-[var(--border-strong)] px-3 py-2 text-[14px] text-[var(--ink)] placeholder:text-[var(--muted)] leading-snug"
            />
            <button
              type="submit"
              disabled={!draft.trim() || isLoading}
              aria-label="Enviar mensagem"
              className="btn btn--primary !min-h-[42px] !px-3.5 shrink-0"
            >
              <Send size={15} aria-hidden="true" />
            </button>
          </div>
          <p className="m-0 mt-1.5 text-[11px] text-[var(--muted)]">
            Enter envia · Shift+Enter quebra linha
          </p>
        </form>
      </dialog>
    </>
  );
}
