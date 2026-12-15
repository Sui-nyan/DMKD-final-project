import "server-only";
import { tool } from "ai";
import { z } from "zod";
import { load } from "@/lib/open-data/common.mjs";
import { querySchools } from "@/lib/open-data/schools.mjs";
import { queryTransactions } from "@/lib/open-data/transactions.mjs";
import { lookupAir } from "@/lib/open-data/air-quality.mjs";
export function createOpenDataTools() {
 return {
  lookup_air_quality: tool({description:"Find nearest reference AQI/PM2.5 station within 30 km of confirmed property coordinates. Never guess coordinates. Cite station, publication time and straight-line distance. stale is not current; station readings are not indoor/property measurements.",inputSchema:z.object({latitude:z.number().min(-90).max(90),longitude:z.number().min(-180).max(180)}),execute:async input=>lookupAir(input)}),
  summarize_transactions: tool({description:"Historical building-sale statistics in an administrative district, NOT current listings or radius search. Use exact building type, confirmed city/district, date range and m2 area range. Excludes remarks and parking transactions; cite sample count, smallSample and source. Never conclude fair value from this alone.",inputSchema:z.object({city:z.string(),district:z.string(),buildingType:z.string(),from:z.iso.date(),to:z.iso.date(),minAreaM2:z.number().positive(),maxAreaM2:z.number().positive()}),execute:async input=>{const data=await load("transaction");if(data.status!=="ok")return data;if(input.from>input.to||input.minAreaM2>input.maxAreaM2)return {status:"needs_clarification",required:["valid_date_and_area_range"]};return {...queryTransactions(data.records,input),source:data.source};}}),
  lookup_school_district: tool({description:"Lookup official school districts by verified city, district, village, neighbor and school year. Never infer a district from the nearest school. Ask for missing address precision; return all shared-district matches.",inputSchema:z.object({city:z.string(),district:z.string(),village:z.string(),neighbor:z.number().int().positive().optional(),year:z.number().int().min(100).max(200),level:z.string().optional()}),execute:async input=>{const data=await load("school");if(data.status!=="ok")return data;return {...querySchools(data.records,input),source:data.source};}}),
 };
}
