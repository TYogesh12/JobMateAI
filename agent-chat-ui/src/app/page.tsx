"use client";

import { Thread } from "@/components/thread";
import { StreamProvider } from "@/providers/Stream";
import { ThreadProvider } from "@/providers/Thread";
import { ArtifactProvider } from "@/components/thread/artifact";
import { Toaster } from "@/components/ui/sonner";
import React, { useState } from "react";
import { Settings } from "lucide-react";
import { SchedulerConfig } from "@/components/settings/scheduler-config";

export default function DemoPage(): React.ReactNode {
  const [showSettings, setShowSettings] = useState(false);

  return (
    <React.Suspense fallback={<div>Loading (layout)...</div>}>
      <Toaster />
      <ThreadProvider>
        <StreamProvider>
          <ArtifactProvider>
            <div className="relative h-screen w-full">
              <div className="absolute top-4 right-4 z-50">
                <button 
                  onClick={() => setShowSettings(!showSettings)}
                  className="p-2 bg-slate-900 border border-slate-800 rounded-full hover:bg-slate-800 text-slate-300 transition-colors shadow-lg"
                >
                  <Settings className="size-5" />
                </button>
              </div>
              
              {showSettings && (
                <div className="absolute top-16 right-4 z-50 animate-in fade-in zoom-in-95 duration-200">
                  <SchedulerConfig />
                </div>
              )}
              
              <Thread />
            </div>
          </ArtifactProvider>
        </StreamProvider>
      </ThreadProvider>
    </React.Suspense>
  );
}
