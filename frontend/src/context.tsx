import { createContext, useContext } from 'react';
import { emptyState, type World, type DeskState, type Evidence } from './api';
import type {AgentAction,ActivityStatus} from './agentState';
export const Context = createContext<{
  world: World | null;
  state: DeskState;
  refresh: () => Promise<void>;
  openEvidence: (id: string, snapshot?: Evidence) => void;
  notify: (message: string) => void;
  agentAction:AgentAction|null;
  agentOpen:boolean;
  beginAction:(title:string,detail:string,kind?:AgentAction['kind'],caseId?:string)=>number;
  finishAction:(id:number,detail:string,status?:ActivityStatus)=>void;
  watchCase:(caseId:string,title:string)=>void;
  showAgent:(caseId?:string)=>void;
  closeAgent:()=>void;
}>({
  world: null,
  state: emptyState,
  refresh: async () => {},
  openEvidence: () => {},
  notify: () => {},
  agentAction:null,agentOpen:false,beginAction:()=>0,finishAction:()=>{},watchCase:()=>{},showAgent:()=>{},closeAgent:()=>{}
});
export const useDesk = () => useContext(Context);
