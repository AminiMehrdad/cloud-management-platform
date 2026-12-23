import { createContext } from "react";
import type { PanelUser } from "../types/api";

export type AuthContextValue = {
  user: PanelUser | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
};

export const AuthContext = createContext<AuthContextValue | undefined>(undefined);
