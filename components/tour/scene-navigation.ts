"use client";

import { createContext } from "react";

export const SceneNavigation = createContext<{
  sceneId: string;
  switchTo: (sceneId: string) => void;
} | null>(null);
