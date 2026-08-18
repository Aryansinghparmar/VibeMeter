import { motion, AnimatePresence } from "framer-motion";
import { useDispatch, useSelector } from "react-redux";
import { RootState, setShowChat } from "@/store";
import { Button } from "@/components/ui/button";
import { MessageCircle, X, Maximize2, Minimize2 } from "lucide-react";
import ChatPage from "./Chat";
import { useState } from "react";
import { cn } from "@/lib/utils";

export function FloatingChat() {
  const showChat = useSelector((state: RootState) => state.chat.showChat);
  const dispatch = useDispatch();
  const vibemeterVisible = useSelector(
    (state: RootState) => state.chat.showVibemeter
  );
  
  const [isMaximized, setIsMaximized] = useState<boolean>(false);

  const setOpen = (open: boolean) => {
    dispatch(setShowChat(open));
    if (!open) setIsMaximized(false); // reset state when closing
  };

  return (
    <>
      {/* Floating chat button */}
      <AnimatePresence>
        {!showChat && (
          <motion.div
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            className="absolute right-6 bottom-6 z-50"
          >
            <Button
              onClick={() => setOpen(true)}
              size="lg"
              className="h-14 w-14 rounded-full bg-brand shadow-float hover:bg-brand/90 relative transition-colors"
            >
              <MessageCircle className="h-6 w-6" />
              {vibemeterVisible && (
                <div className="absolute -top-0.5 -right-0.5 bg-destructive text-white text-xs rounded-full h-5 w-5 flex items-center justify-center">
                  !
                </div>
              )}
            </Button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Chat modal */}
      <AnimatePresence>
        {showChat && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            transition={{ duration: 0.2 }}
            className={cn(
              "absolute z-50 transition-all duration-300 shadow-2xl overflow-hidden",
              isMaximized
                ? "right-0 bottom-0 w-full h-full rounded-none border-none bg-background"
                : "right-0 bottom-0 w-full h-[100dvh] md:right-6 md:bottom-6 md:w-[400px] md:h-[600px] md:max-h-[calc(100vh-48px)] rounded-t-2xl md:rounded-2xl"
            )}
          >
            <div className="relative w-full h-full flex flex-col">
              {/* Maximize/Minimize button */}
              <Button
                onClick={() => setIsMaximized(!isMaximized)}
                size="sm"
                variant="ghost"
                title={isMaximized ? "Restore size" : "Maximize to full screen"}
                className="absolute right-12 top-3 z-10 h-8 w-8 rounded-full bg-transparent p-0 hover:bg-accent transition-colors"
              >
                {isMaximized ? (
                  <Minimize2 className="h-4 w-4" />
                ) : (
                  <Maximize2 className="h-4 w-4" />
                )}
              </Button>

              {/* Close button */}
              <Button
                onClick={() => setOpen(false)}
                size="sm"
                variant="ghost"
                title="Close chat"
                className="absolute right-3 top-3 z-10 h-8 w-8 rounded-full bg-transparent p-0 hover:bg-accent transition-colors"
              >
                <X className="h-4 w-4" />
              </Button>

              {/* Chat component wrapper to ensure it fills the space */}
              <div className="flex-1 w-full h-full overflow-hidden">
                <ChatPage />
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
