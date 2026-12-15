import "server-only";
import { tool } from "ai";
import { z } from "zod";
import { load } from "@/lib/open-data/common.mjs";
import { querySchools } from "@/lib/open-data/schools.mjs";
export function createOpenDataTools() {
 return {
  lookup_school_district: tool({description:"Lookup official school districts by verified city, district, village, neighbor and school year. Never infer a district from the nearest school. Ask for missing address precision; return all shared-district matches.",inputSchema:z.object({city:z.string(),district:z.string(),village:z.string(),neighbor:z.number().int().positive().optional(),year:z.number().int().min(100).max(200),level:z.string().optional()}),execute:async input=>{const data=await load("school");if(data.status!=="ok")return data;return {...querySchools(data.records,input),source:data.source};}}),
 };
}
