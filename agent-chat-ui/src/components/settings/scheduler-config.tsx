"use client";

import { useState } from "react";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Clock, KeyRound, Target, LoaderCircle } from "lucide-react";
import { toast } from "sonner";

export function SchedulerConfig() {
  const [enabled, setEnabled] = useState(false);
  const [apiKey, setApiKey] = useState("");
  const [quota, setQuota] = useState("10");
  const [time, setTime] = useState("09:00");
  const [isLoading, setIsLoading] = useState(false);

  const handleSave = async () => {
    setIsLoading(true);
    // In a real app, this hits Supabase to save to the UserProfile table
    await new Promise(resolve => setTimeout(resolve, 800));
    
    if (enabled && !apiKey) {
      toast.error("Gemini API Key is required for Autonomous Mode");
      setIsLoading(false);
      return;
    }
    
    toast.success("Autonomous Scheduler settings saved!");
    setIsLoading(false);
  };

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 flex flex-col gap-6 w-full max-w-md mx-auto">
      <div className="flex items-center justify-between border-b border-slate-800 pb-4">
        <div>
          <h3 className="text-lg font-semibold text-slate-100">Autonomous Mode</h3>
          <p className="text-sm text-slate-400">Run background scans on a schedule</p>
        </div>
        <Switch checked={enabled} onCheckedChange={setEnabled} />
      </div>
      
      {enabled && (
        <div className="flex flex-col gap-5 animate-in fade-in slide-in-from-top-4">
          
          <div className="flex flex-col gap-2">
            <Label className="flex items-center gap-2 text-slate-300">
              <KeyRound className="size-4 text-cyan-500" />
              Gemini API Key (BYOK)
            </Label>
            <Input 
              type="password" 
              placeholder="AIzaSy..." 
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              className="bg-slate-950 border-slate-700 text-sm"
            />
            <p className="text-xs text-slate-500">Securely stored in Supabase for background runs.</p>
          </div>
          
          <div className="flex flex-col gap-2">
            <Label className="flex items-center gap-2 text-slate-300">
              <Target className="size-4 text-emerald-500" />
              Target "Strong" Matches Quota
            </Label>
            <Input 
              type="number" 
              min="1" 
              max="50"
              value={quota}
              onChange={(e) => setQuota(e.target.value)}
              className="bg-slate-950 border-slate-700 text-sm w-32"
            />
            <p className="text-xs text-slate-500">Scan stops automatically when this quota is hit.</p>
          </div>
          
          <div className="flex flex-col gap-2">
            <Label className="flex items-center gap-2 text-slate-300">
              <Clock className="size-4 text-purple-500" />
              First Run Time
            </Label>
            <Input 
              type="time" 
              value={time}
              onChange={(e) => setTime(e.target.value)}
              className="bg-slate-950 border-slate-700 text-sm w-32"
            />
            <p className="text-xs text-slate-500">Will run every 4 hours starting at this time (default 09:00 AM).</p>
          </div>
          
          <Button 
            onClick={handleSave} 
            disabled={isLoading}
            className="w-full bg-cyan-600 hover:bg-cyan-500 text-slate-950 font-semibold"
          >
            {isLoading ? <LoaderCircle className="size-4 animate-spin mr-2" /> : null}
            Save Configuration
          </Button>
        </div>
      )}
    </div>
  );
}
