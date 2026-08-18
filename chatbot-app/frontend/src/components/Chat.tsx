import React, {
  useState,
  useEffect,
  useRef,
  useCallback,
  useMemo,
} from "react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Card, CardContent } from "@/components/ui/card";
import { Smile, Send, RefreshCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useChat } from "@/hooks/useChat";
import { useDispatch } from "react-redux";
import { setBotThinking } from "@/store";
import { Message } from "@/store";
import { cn } from "@/lib/utils";

/**
 * Defines the structure of a chat message
 * @property {number} id - Unique identifier for the message
 * @property {"user" | "ai"} role - Who sent the message
 * @property {string} text - Content of the message
 * @property {Date} timestamp - When the message was sent
 * @property {boolean} isEdited - Whether the message has been edited
 */

/**
 * ChatPage Component
 * A responsive chat interface that simulates conversation with an AI assistant.
 * Features include:
 * - Message history (with unlimited messages)
 * - Typing indicators
 * - Auto-expanding text input
 * - Emoji picker
 * - Suggested replies
 * - Turn-based conversation flow
 */
export default function ChatPage() {
  // Initial chat history with sample messages
  const {
    messages,
    sendUserMessage,
    inputMessage,
    setInputMessage,
    isThinking,
    isTyping,
    connectionStatus,
    reconnect,
  } = useChat();

  // Predefined quick reply options for common responses

  // State variables for managing the chat interface
  const [showEmojiPicker, setShowEmojiPicker] = useState(false); // Emoji picker visibility
  const [showSuggestions, setShowSuggestions] = useState(false); // Suggested replies visibility

  // Common emoji options for the emoji picker
  const emojis = useMemo(() => ["😊", "👍", "🎉", "❤️", "🙏", "👋"], []);

  // Refs for DOM manipulation
  const messagesEndRef = useRef<HTMLDivElement>(null); // Reference for auto-scrolling
  const inputRef = useRef<HTMLTextAreaElement>(null); // Reference for the textarea
  const dispatch = useDispatch();

  useEffect(() => {
    // Optimized smooth scrolling using native browser animation
    const scrollToBottom = () => {
      messagesEndRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "end",
        inline: "nearest",
      });
    };

    // Use RAF for next frame rendering to ensure smooth animation
    requestAnimationFrame(scrollToBottom);
  }, [messages, isTyping]);

  /**
   * Form submission handler for sending messages
   * @param {React.FormEvent} e - Form event
   */
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendUserMessage();
    dispatch(setBotThinking(true));
  };

  /**
   * Keyboard handler for the textarea
   * Submits on Enter, allows newline on Shift+Enter
   * @param {React.KeyboardEvent<HTMLTextAreaElement>} e - Keyboard event
   */
  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  /**
   * Auto-resize textarea based on content
   * Grows up to 3 lines then shows scrollbar
   * @param {HTMLTextAreaElement} textarea - The textarea element to resize
   */
  const autoGrow = useCallback((textarea: HTMLTextAreaElement) => {
    // Reset height to auto for proper scrollHeight calculation
    textarea.style.height = "auto";

    // Allow growing up to ~3 lines (60px)
    const maxHeight = 60;
    const newHeight = Math.min(textarea.scrollHeight, maxHeight);
    textarea.style.height = `${newHeight}px`;

    // Only show scrollbar when content exceeds max height
    textarea.style.overflowY =
      textarea.scrollHeight > maxHeight ? "auto" : "hidden";
  }, []);

  useEffect(() => {
    if (!showSuggestions) {
      setShowSuggestions(messages.length > 1 && !isTyping);
    }
  }, [showSuggestions, messages, isTyping]);

  return (
    <div
      className="flex flex-col bg-card border-0 md:border md:rounded-lg shadow-overlay w-full h-full"
      style={{
        display: "grid",
        gridTemplateRows: "auto 1fr auto auto",
      }}
    >
      {/* Header - Contains AI profile and status */}
      <div className="flex items-center gap-2 border-b p-3 shadow-sm">
        <Avatar className="h-12 w-12">
          <AvatarImage src="/api/placeholder/48/48" alt="AI Assistant" />
          <AvatarFallback>AI</AvatarFallback>
        </Avatar>
        <div>
          <h1 className="text-xl font-bold text-foreground">Chatbot</h1>
          {connectionStatus === "connected" ? (
            <p className="text-brand">Online</p>
          ) : (
            <div className="flex gap-2">
              {connectionStatus === "connecting" ? (
                <p className="text-yellow-600">Connecting...</p>
              ) : (
                <p className="text-destructive">Disconnected</p>
              )}
              <button onClick={reconnect}>
                <RefreshCcw
                  size={16}
                  className={
                    connectionStatus === "connecting" ? "animate-spin" : ""
                  }
                />
              </button>
            </div>
          )}
        </div>
      </div>

      <div
        className="flex-1 min-h-0 space-y-3 overflow-y-auto p-3 will-change-scroll"
        style={{ scrollBehavior: "smooth", overscrollBehavior: "contain" }}
      >
        {messages.map((message: Message) => {
          // Apply animation to all messages
          return (
            <div
              key={message.id}
              className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
              style={{
                animation: `fadeIn 0.3s ease-out forwards`,
                opacity: 0,
                transform: "translateY(10px)",
              }}
            >
              {/* Show avatar only for AI messages */}
              {message.role === "assistant" && (
                <Avatar className="mr-3 h-10 w-10">
                  <AvatarImage
                    src="/api/placeholder/40/40"
                    alt="AI Assistant"
                  />
                  <AvatarFallback>AI</AvatarFallback>
                </Avatar>
              )}
              {/* Message bubble with different styling for user vs AI */}
              <div
                className={cn(
                  "relative max-w-[75%] p-3",
                  message.role === "user"
                    ? "rounded-tl-xl rounded-br-xl rounded-bl-xl bg-brand text-brand-foreground hover:bg-brand/90"
                    : "rounded-tr-xl rounded-br-xl rounded-bl-xl bg-muted text-foreground hover:bg-accent"
                )}
              >
                <p className="break-words whitespace-pre-wrap">
                  {message.content}
                </p>
              </div>
            </div>
          );
        })}

        {/* Typing indicator - Animated dots to show AI is typing */}
        {isThinking && (
          <div
            className="flex justify-start"
            style={{
              animation: "fadeIn 0.2s ease-out forwards",
              opacity: 0,
            }}
          >
            <Avatar className="mr-3 h-10 w-10">
              <AvatarImage src="/api/placeholder/40/40" alt="AI Assistant" />
              <AvatarFallback>AI</AvatarFallback>
            </Avatar>
            <div className="flex items-center rounded-tr-xl rounded-br-xl rounded-bl-xl bg-muted p-3 text-foreground">
              <span className="flex space-x-1">
                {[1, 2, 3].map((dot) => (
                  <span
                    key={dot}
                    className="h-2 w-2 rounded-full bg-muted-foreground"
                    style={{
                      animation: "bounce 1.4s infinite ease-in-out",
                      animationDelay: `${dot * 0.16}s`,
                      animationFillMode: "both",
                    }}
                  />
                ))}
              </span>
            </div>
          </div>
        )}

        {/* Anchor element for auto-scrolling */}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area - Message composition and sending */}
      <div className="relative border-t p-3">
        <form onSubmit={handleSubmit} className="flex items-center">
          {/* Emoji picker toggle button */}
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="text-muted-foreground transition-transform duration-200 hover:scale-110 hover:text-foreground active:scale-90"
            onClick={() => setShowEmojiPicker(!showEmojiPicker)}
            disabled={isThinking || isTyping || connectionStatus !== 'connected'}
          >
            <Smile size={24} />
          </Button>

          {/* Message input - Auto-growing textarea with scrolling */}
          <div className="relative mx-2 flex-1 overflow-hidden rounded-2xl">
            <textarea
              ref={inputRef}
              value={inputMessage}
              onChange={(e) => {
                setInputMessage(e.target.value);
                autoGrow(e.target);
              }}
              onKeyDown={handleKeyDown}
              disabled={isThinking || isTyping || connectionStatus !== 'connected'}
              placeholder={
                connectionStatus !== 'connected' ? "Chat disconnected..." : isThinking ? "Waiting for response..." : "Type your message..."
              }
              className="textarea-focus-visible w-full resize-none rounded-2xl border border-border text-sm transition-all duration-200 focus:outline-none disabled:opacity-50"
              style={{
                maxHeight: "60px", // Allow up to ~3 lines
                minHeight: "30px", // Start with 1 line
                lineHeight: "1.5",
                display: "flex",
                alignItems: "center",
                boxSizing: "border-box",
                padding: "0 12px",
                overflowY: "hidden",
                overscrollBehavior: "contain", // Prevent scroll chaining
                scrollPadding: "2px", // Add padding for scrollbar
              }}
              rows={1}
            />
          </div>

          {/* Send button - Disabled when waiting for response */}
          <Button
            type="submit"
            size="icon"
            className="rounded-full bg-brand shadow-sm transition-all duration-200 hover:scale-105 hover:bg-brand/90 active:scale-95"
            disabled={isThinking || isTyping || !inputMessage.trim() || connectionStatus !== 'connected'}
          >
            <Send
              size={20}
              className={inputMessage.trim() ? "animate-pulse" : ""}
            />
          </Button>
        </form>

        {/* Emoji Picker - Popup panel for emoji selection */}
        {showEmojiPicker && (
          <Card
            className="absolute right-0 bottom-20 left-0 z-10 shadow-elevated"
            style={{
              animation: "slideUp 0.2s ease-out forwards",
            }}
          >
            <CardContent className="flex max-w-full flex-wrap justify-center gap-2 p-2">
              {emojis.map((emoji) => (
                <Button
                  key={emoji}
                  variant="ghost"
                  className="flex h-12 w-12 items-center justify-center text-2xl transition-transform duration-200 hover:scale-125 active:scale-90"
                  onClick={() => {
                    sendUserMessage(emoji);
                    setShowEmojiPicker(false);
                    inputRef.current?.blur();
                  }}
                >
                  {emoji}
                </Button>
              ))}
            </CardContent>
          </Card>
        )}
      </div>

      {/* Global Styles - Animations and custom styling */}
      <style
        dangerouslySetInnerHTML={{
          __html: `
        /* Message fade-in animation */
        @keyframes fadeIn {
          to { 
            opacity: 1; 
            transform: translateY(0);
          }
        }

        /* Emoji picker slide-up animation */
        @keyframes slideUp {
          from { 
            opacity: 0;
            transform: translateY(20px);
          }
          to { 
            opacity: 1;
            transform: translateY(0);
          }
        }

        /* Typing indicator bouncing dots animation */
        @keyframes bounce {
          0%, 80%, 100% { 
            transform: scale(0);
            opacity: 0.5;
          }
          40% { 
            transform: scale(1);
            opacity: 1;
          }
        }
        
        /* GPU acceleration for animations */
        .flex {
          will-change: transform, opacity;
          transform: translateZ(0);
        }

        /* Optimize scrolling performance */
        .will-change-scroll {
          will-change: scroll-position;
          scroll-behavior: smooth;
          overscroll-behavior: contain;
          -webkit-overflow-scrolling: touch; /* For iOS devices */
        }
        
        /* Hide scrollbar buttons */
        .will-change-scroll::-webkit-scrollbar-button {
          display: none;
        }
        
        /* Custom scrollbar for chat */
        .will-change-scroll::-webkit-scrollbar {
          width: 5px;
        }
        
        .will-change-scroll::-webkit-scrollbar-track {
          background: transparent;
        }
        
        .will-change-scroll::-webkit-scrollbar-thumb {
          background-color: rgba(209, 213, 219, 0.5);
          border-radius: 20px;
        }
        
        /* Textarea styling */
        textarea {
          margin: 0;
          vertical-align: middle;
        }
        
        /* Custom scrollbar styling */
        textarea::-webkit-scrollbar {
          width: 4px;
          height: 4px;
        }
        
        textarea::-webkit-scrollbar-track {
          background: transparent;
          margin: 4px 0;
        }
        
        textarea::-webkit-scrollbar-thumb {
          background-color: #d1d5db;
          border-radius: 20px;
          border: 2px solid transparent;
        }
        
        textarea::-webkit-scrollbar-button {
          display: none;
        }
        
        /* Custom focus state styling for textarea */
        .textarea-focus-visible:focus {
          box-shadow: 0 0 0 3px rgba(163, 230, 53, 0.4);
          border: 2px solid #a3e635 !important; 
          outline: none;
        }
        
        textarea:focus {
          box-shadow: 0 0 0 3px rgba(163, 230, 53, 0.4);
          border: 2px solid #a3e635 !important;
          outline: none;
        }
      `,
        }}
      />
    </div>
  );
}
