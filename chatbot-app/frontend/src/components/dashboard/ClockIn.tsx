import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Calendar, Clock, Coffee, LogOut, Timer } from "lucide-react";
import { format, differenceInMinutes } from "date-fns";
import React, { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import Vibemeter from "@/components/Vibemeter";
import { useDispatch } from "react-redux";
import { setShowChat } from "@/store";
import { cn } from "@/lib/utils";

interface ClockInOutProps {
  className?: string;
  onClockIn?: (time: Date) => void;
  onClockOut?: (time: Date, totalHours: number) => void;
  onBreakStart?: (time: Date) => void;
  onBreakEnd?: (time: Date, breakMinutes: number) => void;
}

const ClockInOut: React.FC<ClockInOutProps> = ({
  onClockIn,
  onClockOut,
  onBreakStart,
  onBreakEnd,
}) => {
  const [currentTime, setCurrentTime] = useState<Date>(new Date());
  const [clockInTime, setClockInTime] = useState<Date | null>(null);
  const [clockOutTime, setClockOutTime] = useState<Date | null>(null);
  const [breakStartTime, setBreakStartTime] = useState<Date | null>(null);
  const [totalBreakMinutes, setTotalBreakMinutes] = useState<number>(0);
  const [isOnBreak, setIsOnBreak] = useState<boolean>(false);
  const [workingTime, setWorkingTime] = useState<string>("0h 0m");
  const [showToastVibemeter, setShowToastVibemeter] = useState<boolean>(false);
  const dispatch = useDispatch();

  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentTime(new Date());

      if (clockInTime && !clockOutTime) {
        let workMinutes =
          differenceInMinutes(new Date(), clockInTime) - totalBreakMinutes;

        if (isOnBreak && breakStartTime) {
          workMinutes -= differenceInMinutes(new Date(), breakStartTime);
        }

        const hours = Math.floor(workMinutes / 60);
        const minutes = workMinutes % 60;
        setWorkingTime(`${hours}h ${minutes}m`);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [clockInTime, clockOutTime, breakStartTime, totalBreakMinutes, isOnBreak]);

  const handleClockIn = () => {
    const now = new Date();
    // Show the toast vibemeter instead of the chat
    setShowToastVibemeter(true);
    setClockInTime(now);
    onClockIn?.(now);
  };

  const handleClockOut = () => {
    const now = new Date();
    setClockOutTime(now);

    if (clockInTime) {
      const totalMinutes =
        differenceInMinutes(now, clockInTime) - totalBreakMinutes;
      const totalHours = totalMinutes / 60;
      onClockOut?.(now, totalHours);
    }
  };

  const handleBreakToggle = () => {
    if (!isOnBreak) {
      const now = new Date();
      setBreakStartTime(now);
      setIsOnBreak(true);
      onBreakStart?.(now);
    } else if (breakStartTime) {
      const now = new Date();
      const breakDuration = differenceInMinutes(now, breakStartTime);
      setTotalBreakMinutes((prev) => prev + breakDuration);
      setIsOnBreak(false);
      setBreakStartTime(null);
      onBreakEnd?.(now, breakDuration);
    }
  };

  const formatTime = (date: Date | null): string => {
    if (!date) return "-";
    return format(date, "h:mm:ss a");
  };

  const handleMoodSelect = (mood: string) => {
    // Handle the mood selection
    console.log(`User mood: ${mood}`);
    // You can add your logic to store or process the mood here

    // Hide the vibemeter
    setShowToastVibemeter(false);
    console.log("Showing chat");
    dispatch(setShowChat(true));

    // Optionally, you can also set Redux state if needed
    // dispatch(setMood(mood));
  };

  const handleCloseVibemeter = () => {
    setShowToastVibemeter(false);
  };

  return (
    <>
      <Card className="w-full mx-auto border shadow-card py-4">
        <CardHeader className="px-6 py-2">
          <div className="flex justify-between items-center">
            <CardTitle className="text-2xl font-semibold text-foreground">
              Clock In / Out
            </CardTitle>
            <span className="text-xs sm:text-sm text-brand font-medium">
              {clockOutTime
                ? "Completed"
                : clockInTime
                  ? "Active"
                  : "Not started"}
            </span>
          </div>
          <div className="flex items-center text-xs sm:text-sm text-muted-foreground mt-1">
            <Calendar className="mr-2 h-4 w-4 text-brand" />
            <span>{format(currentTime, "EEEE, MMMM d, yyyy")}</span>
          </div>
        </CardHeader>

        <CardContent className="space-y-4 px-6">
          {/* Clock In / Out Times */}
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-muted py-4 px-4 rounded-md text-left border flex flex-col gap-0.5">
              <p className="text-xs sm:text-sm text-muted-foreground">Clock In</p>
              <p className="text-xl font-semibold text-foreground truncate">
                {formatTime(clockInTime)}
              </p>
            </div>
            <div className="bg-muted py-4 px-4 rounded-md text-left border flex flex-col gap-0.5">
              <p className="text-xs sm:text-sm text-muted-foreground">Clock Out</p>
              <p className="text-xl font-semibold text-foreground truncate">
                {formatTime(clockOutTime)}
              </p>
            </div>
          </div>

          {/* Current Time and Working Time */}
          <div className="grid grid-cols-2 gap-4 pt-4 text-center">
            <div className="text-left px-4">
              <p className="text-lg sm:text-2xl font-bold text-foreground text-center">
                {format(currentTime, "h:mm:ss a")}
              </p>
              <p className="text-xs sm:text-sm text-muted-foreground text-center">
                Current time
              </p>
            </div>
            <div className="text-left px-4">
              <p className="text-lg sm:text-2xl font-bold text-brand text-center">
                {clockOutTime ? workingTime : clockInTime ? workingTime : "-"}
              </p>
              <p className="text-xs sm:text-sm text-muted-foreground text-center">
                Working time
              </p>
            </div>
          </div>

          {/* Break Status */}
          {clockInTime && !clockOutTime && (
            <div
              className={`text-left p-4 rounded-md ${isOnBreak ? "bg-amber-50 border border-amber-200" : "bg-muted"}`}
            >
              <p className="text-xs sm:text-sm text-muted-foreground">
                {isOnBreak
                  ? `On break: ${formatTime(breakStartTime)}`
                  : totalBreakMinutes > 0
                    ? `Total break: ${Math.floor(totalBreakMinutes / 60)}h ${totalBreakMinutes % 60}m`
                    : "No breaks taken"}
              </p>
            </div>
          )}
        </CardContent>

        <CardFooter className="px-6 pb-3">
          {!clockInTime && (
            <Button
              onClick={handleClockIn}
              className="bg-brand hover:bg-brand/90 text-brand-foreground w-full transition-colors"
            >
              <Clock className="h-4 w-4 mr-2" /> Clock In
            </Button>
          )}

          {clockInTime && !clockOutTime && (
            <div className="grid grid-cols-2 gap-4 w-full">
              <Button
                onClick={handleBreakToggle}
                variant={isOnBreak ? "default" : "outline"}
                className={cn(
                  "flex items-center gap-2",
                  isOnBreak && "bg-amber-500 hover:bg-amber-600 text-white"
                )}
              >
                <Coffee className="h-4 w-4" />
                {isOnBreak ? "End Break" : "Start Break"}
              </Button>

              <Button
                onClick={handleClockOut}
                className="bg-brand hover:bg-brand/90 text-brand-foreground transition-colors"
                disabled={isOnBreak}
              >
                <LogOut className="h-4 w-4 mr-2" /> Clock Out
              </Button>
            </div>
          )}

          {clockOutTime && (
            <div className="w-full text-left text-sm text-muted-foreground">
              <Timer className="inline h-4 w-4 mr-2 text-brand" />
              You've completed your work day!
            </div>
          )}
        </CardFooter>
      </Card>

      {/* Toast Vibemeter */}
      {showToastVibemeter && (
        <div className="fixed bottom-4 right-4 z-60 w-128 animate-in slide-in-from-right-5 fade-in duration-300">
          <Vibemeter
            onMoodSelect={handleMoodSelect}
            onClose={handleCloseVibemeter}
          />
        </div>
      )}
    </>
  );
};

export default ClockInOut;
