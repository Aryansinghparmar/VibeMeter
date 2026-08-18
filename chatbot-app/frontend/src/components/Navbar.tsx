import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Search, Command, Bell } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { useState, useEffect } from "react";

interface NavbarProps {
  name: string;
  id?: string;
}

const Navbar = ({ name, id }: NavbarProps) => {
  const [notifications, setNotifications] = useState<string[]>([]);

  useEffect(() => {
    if (!id) return;
    
    const socket = new WebSocket(`${import.meta.env.VITE_WS_URL}/api/ws/${id}`);
    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.event === "meeting_update") {
          setNotifications(prev => [data.message, ...prev]);
        }
      } catch (e) {
        console.error("Error parsing websocket message", e);
      }
    };

    return () => {
      socket.close();
    };
  }, [id]);

  return (
    <header className="bg-card border-b px-6 py-3">
      <div className="flex items-center justify-between">
        <Tabs defaultValue="dashboard">
          <TabsList className="bg-transparent p-0 h-auto">
            <TabsTrigger
              value="dashboard"
              className="text-sm font-medium px-4 py-2 data-[state=active]:bg-transparent data-[state=active]:text-brand data-[state=active]:shadow-none border-transparent data-[state=active]:border-brand rounded-none"
            >
              Dashboard
            </TabsTrigger>
          </TabsList>
        </Tabs>

        <div className="flex items-center gap-4">
          <div className="relative">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              type="search"
              placeholder="Search anything..."
              className="pl-9 w-64 bg-muted border-border"
            />
          </div>
          <div className="flex items-center gap-1 text-muted-foreground">
            <Command className="h-4 w-4" />
            <span className="text-sm">F</span>
          </div>
          <Popover>
            <PopoverTrigger asChild>
              <Button variant="ghost" size="icon" className="relative">
                <Bell className="h-5 w-5 text-muted-foreground" />
                {notifications.length > 0 && (
                  <span className="absolute top-1 right-1 h-2 w-2 bg-destructive rounded-full"></span>
                )}
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-80 p-4" align="end">
              <h4 className="font-semibold mb-2">Notifications</h4>
              {notifications.length === 0 ? (
                <p className="text-sm text-muted-foreground">No new notifications</p>
              ) : (
                <ul className="space-y-2 max-h-64 overflow-y-auto">
                  {notifications.map((note, idx) => (
                    <li key={idx} className="text-sm p-2 bg-muted rounded-md border-l-2 border-brand">
                      {note}
                    </li>
                  ))}
                </ul>
              )}
            </PopoverContent>
          </Popover>
          <Avatar className="h-8 w-8">
            <AvatarImage src="/placeholder-user.jpg" />
            <AvatarFallback className="bg-brand text-brand-foreground">
              {name.charAt(0)}
            </AvatarFallback>
          </Avatar>
        </div>
      </div>
    </header>
  );
};

export default Navbar;
