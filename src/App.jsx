import { useState, useMemo, useCallback, useRef, useEffect } from "react";

// ──────────────────────────────────────────────────
// DATA
// ──────────────────────────────────────────────────
const LEADS_DATA = [
  { id: 1, score: 40, owner: "GARCIA MARIA L", ownerType: "Individual", address: "789 PALM AVE", city: "FORT MYERS", state: "FL", zip: "33901", propType: "residential_single_family", assessed: 345000, taxable: 310000, saleDate: "2015-06-20", salePrice: 195000, yearBuilt: 1985, sqft: 2200, units: 1, absentee: true, multiProp: false, propCount: 1, recentPurchase: false, taxDelinquent: false, mailAddr: "456 OAK BLVD", mailCity: "NAPLES", mailState: "FL", mailZip: "34102", source: "lee_county_parcels", parcelId: "01-44-25-08-00001.0020", reasons: ["Absentee owner: +15", "High equity (1.77x): +15", "Long hold (10.7yr): +10"], breakdown: { absentee: 15, equity: 15, longHold: 10, multiProp: 0, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 2, score: 40, owner: "JOHNSON WILLIAM T & CAROL A", ownerType: "Individual", address: "9800 GLADIOLUS DR", city: "FORT MYERS", state: "FL", zip: "33908", propType: "residential_condo", assessed: 410000, taxable: 370000, saleDate: "2012-08-12", salePrice: 175000, yearBuilt: 2007, sqft: 1600, units: 1, absentee: true, multiProp: false, propCount: 1, recentPurchase: false, taxDelinquent: false, mailAddr: "9800 GLADIOLUS DR", mailCity: "CHICAGO", mailState: "IL", mailZip: "60614", source: "lee_county_parcels", parcelId: "03-44-25-10-00005.0010", reasons: ["Absentee owner: +15", "High equity (2.34x): +15", "Long hold (13.5yr): +10"], breakdown: { absentee: 15, equity: 15, longHold: 10, multiProp: 0, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 3, score: 40, owner: "WILSON ROBERT E", ownerType: "Individual", address: "1010 PONDELLA RD", city: "N FORT MYERS", state: "FL", zip: "33903", propType: "residential_single_family", assessed: 225000, taxable: 200000, saleDate: "2010-12-01", salePrice: 89000, yearBuilt: 1982, sqft: 1350, units: 1, absentee: true, multiProp: false, propCount: 1, recentPurchase: false, taxDelinquent: false, mailAddr: "55 W MONROE ST APT 3200", mailCity: "CHICAGO", mailState: "IL", mailZip: "60603", source: "lee_county_parcels", parcelId: "06-44-25-13-00010.0010", reasons: ["Absentee owner: +15", "High equity (2.53x): +15", "Long hold (15.2yr): +10"], breakdown: { absentee: 15, equity: 15, longHold: 10, multiProp: 0, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 4, score: 24, owner: "SUNSHINE INVESTMENT GROUP LLC", ownerType: "Entity", address: "4400 CLEVELAND AVE", city: "FORT MYERS", state: "FL", zip: "33901", propType: "commercial_shopping_center", assessed: 3200000, taxable: 2950000, saleDate: "2018-02-28", salePrice: 2400000, yearBuilt: 1995, sqft: 25000, units: 8, absentee: true, multiProp: true, propCount: 3, recentPurchase: false, taxDelinquent: false, mailAddr: "PO BOX 5001", mailCity: "MIAMI", mailState: "FL", mailZip: "33101", source: "lee_county_parcels", parcelId: "04-44-25-11-00006.0010", reasons: ["Absentee owner: +15", "Multi-property (3): +4", "Commercial: +5"], breakdown: { absentee: 15, equity: 0, longHold: 0, multiProp: 4, commercial: 5, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 5, score: 24, owner: "SUNSHINE INVESTMENT GROUP LLC", ownerType: "Entity", address: "4410 CLEVELAND AVE", city: "FORT MYERS", state: "FL", zip: "33901", propType: "commercial_restaurant", assessed: 580000, taxable: 540000, saleDate: "2018-02-28", salePrice: 450000, yearBuilt: 1990, sqft: 3200, units: 1, absentee: true, multiProp: true, propCount: 3, recentPurchase: false, taxDelinquent: false, mailAddr: "PO BOX 5001", mailCity: "MIAMI", mailState: "FL", mailZip: "33101", source: "lee_county_parcels", parcelId: "04-44-25-11-00006.0020", reasons: ["Absentee owner: +15", "Multi-property (3): +4", "Commercial: +5"], breakdown: { absentee: 15, equity: 0, longHold: 0, multiProp: 4, commercial: 5, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 6, score: 22, owner: "GULF COAST PROPERTIES LLC", ownerType: "Entity", address: "1500 COLONIAL BLVD", city: "FORT MYERS", state: "FL", zip: "33907", propType: "commercial_office", assessed: 1250000, taxable: 1100000, saleDate: "2020-11-05", salePrice: 980000, yearBuilt: 2005, sqft: 8500, units: 1, absentee: true, multiProp: true, propCount: 2, recentPurchase: false, taxDelinquent: false, mailAddr: "2200 FIRST ST STE 300", mailCity: "FORT MYERS", mailState: "FL", mailZip: "33901", source: "lee_county_parcels", parcelId: "02-44-25-09-00003.0010", reasons: ["Absentee owner: +15", "Multi-property (2): +2", "Commercial: +5"], breakdown: { absentee: 15, equity: 0, longHold: 0, multiProp: 2, commercial: 5, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 7, score: 22, owner: "GULF COAST PROPERTIES LLC", ownerType: "Entity", address: "1520 COLONIAL BLVD", city: "FORT MYERS", state: "FL", zip: "33907", propType: "commercial_warehouse", assessed: 890000, taxable: 820000, saleDate: "2020-11-05", salePrice: 720000, yearBuilt: 2001, sqft: 12000, units: 1, absentee: true, multiProp: true, propCount: 2, recentPurchase: false, taxDelinquent: false, mailAddr: "2200 FIRST ST STE 300", mailCity: "FORT MYERS", mailState: "FL", mailZip: "33901", source: "lee_county_parcels", parcelId: "02-44-25-09-00003.0020", reasons: ["Absentee owner: +15", "Multi-property (2): +2", "Commercial: +5"], breakdown: { absentee: 15, equity: 0, longHold: 0, multiProp: 2, commercial: 5, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 8, score: 19, owner: "SUNSHINE INVESTMENT GROUP LLC", ownerType: "Entity", address: "4420 CLEVELAND AVE", city: "FORT MYERS", state: "FL", zip: "33901", propType: "residential_multi_family", assessed: 920000, taxable: 860000, saleDate: "2024-09-15", salePrice: 850000, yearBuilt: 2010, sqft: 6800, units: 12, absentee: true, multiProp: true, propCount: 3, recentPurchase: false, taxDelinquent: false, mailAddr: "PO BOX 5001", mailCity: "MIAMI", mailState: "FL", mailZip: "33101", source: "lee_county_parcels", parcelId: "04-44-25-11-00006.0030", reasons: ["Absentee owner: +15", "Multi-property (3): +4"], breakdown: { absentee: 15, equity: 0, longHold: 0, multiProp: 4, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 9, score: 15, owner: "LEE COUNTY LAND TRUST 2019-A", ownerType: "Entity", address: "2750 WINKLER AVE", city: "FORT MYERS", state: "FL", zip: "33916", propType: "residential_multi_family", assessed: 1800000, taxable: 1650000, saleDate: "2019-04-10", salePrice: 1500000, yearBuilt: 2000, sqft: 15000, units: 24, absentee: true, multiProp: false, propCount: 1, recentPurchase: false, taxDelinquent: false, mailAddr: "C/O TRUSTEE SERVICES INC", mailCity: "FT LAUDERDALE", mailState: "FL", mailZip: "33301", source: "lee_county_parcels", parcelId: "06-44-25-13-00009.0010", reasons: ["Absentee owner: +15"], breakdown: { absentee: 15, equity: 0, longHold: 0, multiProp: 0, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 10, score: 15, owner: "BROWN PATRICIA A ETAL", ownerType: "Entity", address: "7700 COLLEGE PKWY", city: "FORT MYERS", state: "FL", zip: "33907", propType: "commercial_store", assessed: 675000, taxable: 620000, saleDate: "2008-09-30", salePrice: 550000, yearBuilt: 1988, sqft: 4200, units: 1, absentee: false, multiProp: false, propCount: 1, recentPurchase: false, taxDelinquent: false, mailAddr: "7700 COLLEGE PKWY", mailCity: "FORT MYERS", mailState: "FL", mailZip: "33907", source: "lee_county_parcels", parcelId: "07-44-25-14-00012.0010", reasons: ["Commercial: +5", "Long hold (17.4yr): +10"], breakdown: { absentee: 0, equity: 0, longHold: 10, multiProp: 0, commercial: 5, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 11, score: 0, owner: "SMITH JOHN R", ownerType: "Individual", address: "123 MAPLE DR", city: "FORT MYERS", state: "FL", zip: "33901", propType: "residential_single_family", assessed: 285000, taxable: 260000, saleDate: "2019-03-15", salePrice: 210000, yearBuilt: 1998, sqft: 1850, units: 1, absentee: false, multiProp: false, propCount: 1, recentPurchase: false, taxDelinquent: false, mailAddr: "123 MAPLE DR", mailCity: "FORT MYERS", mailState: "FL", mailZip: "33901", source: "lee_county_parcels", parcelId: "01-44-25-08-00001.0010", reasons: [], breakdown: { absentee: 0, equity: 0, longHold: 0, multiProp: 0, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 12, score: 0, owner: "NGUYEN THI P", ownerType: "Individual", address: "302 SE 47TH TER", city: "CAPE CORAL", state: "FL", zip: "33904", propType: "residential_single_family", assessed: 195000, taxable: 180000, saleDate: "2025-01-05", salePrice: 215000, yearBuilt: 2003, sqft: 1450, units: 1, absentee: false, multiProp: false, propCount: 1, recentPurchase: true, taxDelinquent: false, mailAddr: "302 SE 47TH TER", mailCity: "CAPE CORAL", mailState: "FL", mailZip: "33904", source: "lee_county_parcels", parcelId: "05-44-25-12-00007.0010", reasons: [], breakdown: { absentee: 0, equity: 0, longHold: 0, multiProp: 0, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 13, score: 0, owner: "MARTINEZ ROBERTO", ownerType: "Individual", address: "8877 DANIELS PKWY APT 204", city: "FORT MYERS", state: "FL", zip: "33912", propType: "residential_condo", assessed: 165000, taxable: 150000, saleDate: "2021-07-22", salePrice: 135000, yearBuilt: 2015, sqft: 950, units: 1, absentee: false, multiProp: false, propCount: 1, recentPurchase: false, taxDelinquent: false, mailAddr: "8877 DANIELS PKWY APT 204", mailCity: "FORT MYERS", mailState: "FL", mailZip: "33912", source: "lee_county_parcels", parcelId: "05-44-25-12-00008.0010", reasons: [], breakdown: { absentee: 0, equity: 0, longHold: 0, multiProp: 0, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 14, score: 0, owner: "CHEN DAVID & LISA", ownerType: "Individual", address: "1234 MCGREGOR BLVD", city: "FORT MYERS", state: "FL", zip: "33919", propType: "residential_single_family", assessed: 520000, taxable: 480000, saleDate: "2016-05-15", salePrice: 385000, yearBuilt: 1975, sqft: 2800, units: 1, absentee: false, multiProp: false, propCount: 1, recentPurchase: false, taxDelinquent: false, mailAddr: "1234 MCGREGOR BLVD", mailCity: "FORT MYERS", mailState: "FL", mailZip: "33919", source: "lee_county_parcels", parcelId: "07-44-25-14-00011.0010", reasons: [], breakdown: { absentee: 0, equity: 0, longHold: 0, multiProp: 0, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
  { id: 15, score: 0, owner: "ADAMS JAMES M", ownerType: "Individual", address: "445 BAYSHORE DR", city: "FM BEACH", state: "FL", zip: "33931", propType: "residential_single_family", assessed: 890000, taxable: 810000, saleDate: "2017-03-01", salePrice: 650000, yearBuilt: 2006, sqft: 2100, units: 1, absentee: false, multiProp: false, propCount: 1, recentPurchase: false, taxDelinquent: false, mailAddr: "445 BAYSHORE DR", mailCity: "FORT MYERS BEACH", mailState: "FL", mailZip: "33931", source: "lee_county_parcels", parcelId: "08-44-25-15-00013.0010", reasons: [], breakdown: { absentee: 0, equity: 0, longHold: 0, multiProp: 0, commercial: 0, taxDelinq: 0, contact: 0, recentPurch: 0, permit: 0 }},
];

// ──────────────────────────────────────────────────
// SKIP TRACE AI AGENT (calls Claude API w/ web search)
// ──────────────────────────────────────────────────
const SKIP_TRACE_SYSTEM_PROMPT = `You are a professional skip tracing research agent for a property lead system. Your job is to find publicly available contact information for property owners using web search.

YOUR PRIMARY TARGETS (in priority order):
1. PHONE NUMBERS - landline, mobile, business phone. Search business listings, corporate filings, public directories, Sunbiz filings, BBB, Yelp, Google Maps business listings, Chamber of Commerce directories.
2. PHYSICAL ADDRESSES - any address beyond what we already have (mailing/property). Search for: business office addresses, registered agent addresses, other property addresses, PO boxes from filings.
3. EMAIL ADDRESSES - business email, personal email from company websites, public filings, press releases, LinkedIn contact info if public.
4. SOCIAL MEDIA - LinkedIn, Facebook business pages, Instagram business, Twitter/X, company website.

SEARCH STRATEGY:
- For LLCs/Entities: ALWAYS search Florida Sunbiz (search.sunbiz.org) for the entity to find registered agent name, registered agent address, principal address, mailing address, and officer/director names. Then search for those PEOPLE by name to find their phone and email.
- For individuals: Search their name + city + state. Look for professional licenses (FL DBPR), business ownership, LinkedIn, real estate agent profiles, contractor licenses, or any professional directory listing.
- Search Google Maps / business directories for phone numbers associated with business addresses.
- Search local news, press releases, or public meeting minutes for contact details.

IMPORTANT RULES:
- Only report information you actually find from legitimate, publicly available sources
- NEVER fabricate or guess contact information
- Assign confidence scores honestly: high (0.8-1.0) only for directly verified info, medium (0.5-0.7) for likely matches, low (0.1-0.4) for possible matches
- Do NOT use or reference any paid people-search or data broker sites (no Spokeo, BeenVerified, TruePeopleSearch, WhitePages premium, etc.)
- Phone numbers should be in format: (XXX) XXX-XXXX or +1XXXXXXXXXX

Respond ONLY with valid JSON in this exact format (no markdown, no backticks, no explanation):
{
  "owner_name": "the name searched",
  "phones": [{"value": "(239) 555-1234", "type": "business|mobile|landline|unknown", "confidence": 0.7, "source": "where found"}],
  "addresses": [{"value": "123 Main St, City, ST 12345", "type": "business|registered_agent|principal|other", "confidence": 0.8, "source": "where found"}],
  "emails": [{"value": "email@example.com", "confidence": 0.7, "source": "where found"}],
  "social_media": [{"platform": "LinkedIn/Facebook/etc", "url": "profile url", "confidence": 0.8, "source": "search result"}],
  "additional_info": {"registered_agent": "", "registered_agent_address": "", "principal_address": "", "officers": "", "business_website": "", "notes": ""},
  "search_summary": "Brief description of what was found and search quality"
}

If you cannot find anything, return the same JSON structure with empty arrays and a search_summary explaining why.`;

async function runSkipTraceAgent(lead) {
  const isEntity = lead.ownerType === "Entity";
  const searchContext = isEntity
    ? `I need to skip trace the business entity "${lead.owner}" - a property owner in ${lead.city}, ${lead.state} ${lead.zip}.

Known info:
- Mailing address: ${lead.mailAddr}, ${lead.mailCity}, ${lead.mailState} ${lead.mailZip}
- Property address: ${lead.address}, ${lead.city}, ${lead.state} ${lead.zip}
- Property type: ${lead.propType}
- Assessed value: $${lead.assessed?.toLocaleString()}

REQUIRED SEARCHES:
1. Search Florida Sunbiz (search.sunbiz.org) for "${lead.owner}" to get registered agent name, registered agent address, principal address, officers/directors
2. Search for the registered agent or officers by name to find their phone number and email
3. Search Google for "${lead.owner}" + "Fort Myers" or "Florida" to find business website, phone number, Google Maps listing
4. Search for any BBB listing, Yelp page, or business directory entry with a phone number
5. Check if they have a company website with a contact page

I need: phone numbers, additional addresses (beyond what I have), emails, and any social media profiles.`
    : `I need to skip trace "${lead.owner}" - an individual property owner in ${lead.city}, ${lead.state} ${lead.zip}.

Known info:
- Mailing address: ${lead.mailAddr}, ${lead.mailCity}, ${lead.mailState} ${lead.mailZip}
- Property address: ${lead.address}, ${lead.city}, ${lead.state} ${lead.zip}
- Absentee owner: ${lead.absentee ? "Yes (lives at mailing address, not property)" : "No (lives at property)"}

REQUIRED SEARCHES:
1. Search for "${lead.owner}" + "${lead.mailCity}" OR "${lead.city}" to find any public phone listing, professional profile, or business ownership
2. Search Florida DBPR (myfloridalicense.com) for professional licenses under this name
3. Search LinkedIn for "${lead.owner}" in ${lead.mailState === "FL" ? "Florida" : lead.mailCity + " " + lead.mailState}
4. Search for any business ownership (Sunbiz) under this name - they may own an LLC
5. Check local directories, news mentions, or professional associations

I need: phone numbers (top priority), any additional addresses, email addresses, and social media profiles.`;

  const response = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      model: "claude-sonnet-4-20250514",
      max_tokens: 1000,
      system: SKIP_TRACE_SYSTEM_PROMPT,
      messages: [{ role: "user", content: searchContext }],
      tools: [{ type: "web_search_20250305", name: "web_search" }],
    }),
  });

  const data = await response.json();
  const textBlocks = (data.content || []).filter((b) => b.type === "text").map((b) => b.text).join("\n");

  // Parse JSON from response
  try {
    const cleaned = textBlocks.replace(/```json\s*/g, "").replace(/```\s*/g, "").trim();
    // Find the JSON object in the response
    const jsonMatch = cleaned.match(/\{[\s\S]*\}/);
    if (jsonMatch) {
      return JSON.parse(jsonMatch[0]);
    }
  } catch (e) {
    console.error("Parse error:", e, textBlocks);
  }

  return {
    owner_name: lead.owner,
    emails: [],
    phones: [],
    social_media: [],
    additional_info: { notes: "Agent returned non-parseable response: " + textBlocks.substring(0, 200) },
    search_summary: "Could not parse agent response",
  };
}

// ──────────────────────────────────────────────────
// UI COMPONENTS
// ──────────────────────────────────────────────────
const fmt = (n) => (n != null ? n.toLocaleString("en-US") : "\u2014");
const fmtUSD = (n) => (n != null ? "$" + n.toLocaleString("en-US") : "\u2014");

function ScoreBar({ score }) {
  const pct = Math.min((score / 100) * 100, 100);
  const color = score >= 30 ? "#22c55e" : score >= 15 ? "#eab308" : score > 0 ? "#f97316" : "#374151";
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <div style={{ width: 72, height: 7, background: "#1a2332", borderRadius: 4, overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, height: "100%", background: color, borderRadius: 4, transition: "width 0.5s ease" }} />
      </div>
      <span style={{ fontFamily: "var(--mono)", fontWeight: 700, fontSize: 13, color, minWidth: 26 }}>{score}</span>
    </div>
  );
}

function Badge({ children, color = "#64748b", bg }) {
  return (
    <span style={{ display: "inline-block", padding: "2px 7px", borderRadius: 4, fontSize: 10, fontWeight: 700, letterSpacing: 0.6, textTransform: "uppercase", color, background: bg || color + "18", border: `1px solid ${color}25`, whiteSpace: "nowrap" }}>
      {children}
    </span>
  );
}

function StatCard({ label, value, sub, accent = "#60a5fa" }) {
  return (
    <div style={{ background: "#0d1520", border: "1px solid #1a2332", borderRadius: 10, padding: "14px 18px", flex: "1 1 140px", minWidth: 130 }}>
      <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1.3, color: "#4a5568", marginBottom: 5 }}>{label}</div>
      <div style={{ fontSize: 26, fontWeight: 800, color: accent, fontFamily: "var(--mono)", lineHeight: 1 }}>{value}</div>
      {sub && <div style={{ fontSize: 10, color: "#3a4555", marginTop: 4 }}>{sub}</div>}
    </div>
  );
}

function ConfidenceDot({ confidence }) {
  const color = confidence >= 0.7 ? "#22c55e" : confidence >= 0.4 ? "#eab308" : "#f97316";
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
      <span style={{ width: 6, height: 6, borderRadius: "50%", background: color, display: "inline-block" }} />
      <span style={{ fontSize: 10, color, fontFamily: "var(--mono)", fontWeight: 600 }}>{Math.round(confidence * 100)}%</span>
    </span>
  );
}

function PulsingDot() {
  return (
    <span style={{ display: "inline-block", width: 8, height: 8, borderRadius: "50%", background: "#22c55e", animation: "pulse 1.5s infinite" }}>
      <style>{`@keyframes pulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.4; transform: scale(0.7); } }`}</style>
    </span>
  );
}

function AgentLogEntry({ entry }) {
  const iconMap = { search: "\uD83D\uDD0D", found: "\u2705", warn: "\u26A0\uFE0F", error: "\u274C", info: "\u2139\uFE0F", start: "\uD83E\uDD16", done: "\uD83C\uDFC1" };
  return (
    <div style={{ display: "flex", gap: 8, padding: "4px 0", fontSize: 12, color: entry.type === "error" ? "#ef4444" : entry.type === "found" ? "#22c55e" : "#8896a8", lineHeight: 1.5, borderBottom: "1px solid #1a233210" }}>
      <span style={{ flexShrink: 0, width: 18, textAlign: "center" }}>{iconMap[entry.type] || "\u25CB"}</span>
      <span style={{ flex: 1 }}>{entry.message}</span>
      <span style={{ fontSize: 10, color: "#3a4555", flexShrink: 0, fontFamily: "var(--mono)" }}>{entry.time}</span>
    </div>
  );
}

// ──────────────────────────────────────────────────
// SKIP TRACE PANEL (detail panel with agent)
// ──────────────────────────────────────────────────
function SkipTracePanel({ lead, onClose, skipCache, setSkipCache }) {
  const [agentStatus, setAgentStatus] = useState("idle"); // idle | running | done | error
  const [agentLog, setAgentLog] = useState([]);
  const [result, setResult] = useState(null);
  const logEndRef = useRef(null);

  // Check cache on mount
  useEffect(() => {
    if (skipCache[lead.id]) {
      setResult(skipCache[lead.id]);
      setAgentStatus("done");
    } else {
      setAgentStatus("idle");
      setResult(null);
      setAgentLog([]);
    }
  }, [lead.id]);

  useEffect(() => {
    if (logEndRef.current) logEndRef.current.scrollIntoView({ behavior: "smooth" });
  }, [agentLog]);

  const timeNow = () => new Date().toLocaleTimeString("en-US", { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" });

  const addLog = (type, message) => {
    setAgentLog((prev) => [...prev, { type, message, time: timeNow() }]);
  };

  const runAgent = async () => {
    setAgentStatus("running");
    setAgentLog([]);
    setResult(null);

    addLog("start", `Skip trace agent initialized for: ${lead.owner}`);
    addLog("info", `Owner type: ${lead.ownerType} | Location: ${lead.city}, ${lead.state}`);
    addLog("search", `Launching web search via Claude API with web_search tool...`);

    if (lead.ownerType === "Entity") {
      addLog("search", `Searching FL Sunbiz for registered agent & officers...`);
      addLog("search", `Searching business directories and corporate websites...`);
    } else {
      addLog("search", `Searching LinkedIn and professional directories...`);
      addLog("search", `Searching public records and business listings...`);
    }

    try {
      const traceResult = await runSkipTraceAgent(lead);
      setResult(traceResult);
      setSkipCache((prev) => ({ ...prev, [lead.id]: traceResult }));

      const totalFound =
        (traceResult.emails?.length || 0) + (traceResult.phones?.length || 0) + (traceResult.social_media?.length || 0) + (traceResult.addresses?.length || 0);

      if (totalFound > 0) {
        if (traceResult.phones?.length) addLog("found", `Found ${traceResult.phones.length} phone number(s)`);
        if (traceResult.addresses?.length) addLog("found", `Found ${traceResult.addresses.length} address(es)`);
        if (traceResult.emails?.length) addLog("found", `Found ${traceResult.emails.length} email(s)`);
        if (traceResult.social_media?.length) addLog("found", `Found ${traceResult.social_media.length} social profile(s)`);
        if (traceResult.additional_info?.registered_agent) addLog("found", `Found registered agent: ${traceResult.additional_info.registered_agent}`);
      } else {
        addLog("warn", "No direct contact info found from public sources");
      }

      addLog("done", `Agent complete. ${totalFound} contact point(s) discovered.`);
      setAgentStatus("done");
    } catch (err) {
      addLog("error", `Agent error: ${err.message}`);
      setAgentStatus("error");
    }
  };

  const scoreColor = lead.score >= 30 ? "#22c55e" : lead.score >= 15 ? "#eab308" : "#475569";

  return (
    <div style={{ position: "fixed", top: 0, right: 0, bottom: 0, width: "min(560px, 94vw)", background: "#0a1018", borderLeft: "1px solid #1a2332", zIndex: 100, overflowY: "auto", boxShadow: "-12px 0 60px #00000090", animation: "slideIn 0.2s ease-out", display: "flex", flexDirection: "column" }}>
      <style>{`@keyframes slideIn { from { transform: translateX(100%); } to { transform: translateX(0); } }`}</style>

      {/* Header */}
      <div style={{ padding: "16px 20px", borderBottom: "1px solid #1a2332", flexShrink: 0, background: "#0d1520" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <div style={{ fontSize: 8, textTransform: "uppercase", letterSpacing: 2, color: "#3a4555", marginBottom: 3 }}>Lead Detail + Skip Trace</div>
            <div style={{ fontSize: 18, fontWeight: 800, color: "#e8ecf1" }}>{lead.owner}</div>
            <div style={{ display: "flex", gap: 5, marginTop: 5, flexWrap: "wrap" }}>
              <Badge color={lead.ownerType === "Entity" ? "#a78bfa" : "#60a5fa"}>{lead.ownerType}</Badge>
              {lead.absentee && <Badge color="#f97316">Absentee</Badge>}
              {lead.multiProp && <Badge color="#e879f9">Multi-Prop ({lead.propCount})</Badge>}
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{ textAlign: "center" }}>
              <div style={{ fontSize: 32, fontWeight: 900, fontFamily: "var(--mono)", color: scoreColor, lineHeight: 1 }}>{lead.score}</div>
              <div style={{ fontSize: 8, textTransform: "uppercase", letterSpacing: 1.5, color: "#3a4555" }}>Score</div>
            </div>
            <button onClick={onClose} style={{ background: "none", border: "1px solid #243044", borderRadius: 6, color: "#607080", cursor: "pointer", padding: "5px 9px", fontSize: 13 }}>{"\u2715"}</button>
          </div>
        </div>
      </div>

      <div style={{ flex: 1, overflowY: "auto", padding: "16px 20px" }}>
        {/* Property & Owner Info */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 16 }}>
          {[
            ["Property", `${lead.address}, ${lead.city}, ${lead.state} ${lead.zip}`],
            ["Mailing", `${lead.mailAddr}, ${lead.mailCity}, ${lead.mailState} ${lead.mailZip}`],
            ["Parcel", lead.parcelId],
            ["Type", lead.propType.replace(/_/g, " ")],
            ["Assessed", fmtUSD(lead.assessed)],
            ["Last Sale", `${fmtUSD(lead.salePrice)} (${lead.saleDate})`],
          ].map(([l, v]) => (
            <div key={l}>
              <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 1, color: "#3a4555", marginBottom: 1 }}>{l}</div>
              <div style={{ fontSize: 12, color: "#a0aab4", wordBreak: "break-word" }}>{v}</div>
            </div>
          ))}
        </div>

        {/* Score Reasons */}
        {lead.reasons.length > 0 && (
          <div style={{ marginBottom: 16, padding: "10px 12px", background: "#0d1520", borderRadius: 8, border: "1px solid #1a2332" }}>
            <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a4555", marginBottom: 6 }}>Score Reasons</div>
            {lead.reasons.map((r, i) => (
              <div key={i} style={{ fontSize: 11, color: "#8896a8", padding: "2px 0" }}>{"\u2192"} {r}</div>
            ))}
          </div>
        )}

        {/* ─── SKIP TRACE AGENT SECTION ─── */}
        <div style={{ border: "1px solid #1e3a5f", borderRadius: 10, overflow: "hidden", marginBottom: 16 }}>
          <div style={{ padding: "12px 16px", background: "linear-gradient(135deg, #0c1a2e 0%, #0d1520 100%)", borderBottom: "1px solid #1e3a5f", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ fontSize: 16 }}>{"\uD83E\uDD16"}</span>
              <div>
                <div style={{ fontSize: 13, fontWeight: 700, color: "#60a5fa" }}>AI Skip Trace Agent</div>
                <div style={{ fontSize: 10, color: "#3a5570" }}>Claude + Web Search | Public sources only</div>
              </div>
            </div>
            {agentStatus === "running" ? (
              <div style={{ display: "flex", alignItems: "center", gap: 6, padding: "5px 12px", borderRadius: 6, background: "#22c55e15", border: "1px solid #22c55e30" }}>
                <PulsingDot />
                <span style={{ fontSize: 11, color: "#22c55e", fontWeight: 600 }}>Searching...</span>
              </div>
            ) : (
              <button
                onClick={runAgent}
                disabled={agentStatus === "running"}
                style={{
                  padding: "7px 16px", borderRadius: 6, border: "none", cursor: "pointer", fontSize: 12, fontWeight: 700,
                  background: agentStatus === "done" ? "#1e3a5f" : "linear-gradient(135deg, #2563eb, #1d4ed8)",
                  color: agentStatus === "done" ? "#60a5fa" : "#fff",
                  letterSpacing: 0.3,
                }}
              >
                {agentStatus === "done" ? "\u21BB Re-run" : agentStatus === "error" ? "\u21BB Retry" : "\u25B6 Run Skip Trace"}
              </button>
            )}
          </div>

          {/* Agent Log */}
          {agentLog.length > 0 && (
            <div style={{ padding: "8px 14px", background: "#080e18", maxHeight: 160, overflowY: "auto", borderBottom: result ? "1px solid #1a2332" : "none" }}>
              {agentLog.map((entry, i) => (
                <AgentLogEntry key={i} entry={entry} />
              ))}
              <div ref={logEndRef} />
            </div>
          )}

          {/* Results */}
          {result && (
            <div style={{ padding: "14px 16px", background: "#0d1520" }}>

              {/* PHONES - TOP PRIORITY */}
              <div style={{ marginBottom: 14 }}>
                <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1.2, color: result.phones?.length ? "#22c55e" : "#3a5570", marginBottom: 6, display: "flex", alignItems: "center", gap: 6 }}>
                  <span style={{ fontSize: 14 }}>{"\uD83D\uDCDE"}</span> Phone Numbers {result.phones?.length ? `(${result.phones.length})` : ""}
                </div>
                {result.phones?.length > 0 ? result.phones.map((p, i) => (
                  <div key={i} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "8px 12px", background: "#0a1018", borderRadius: 8, border: "1px solid #1e3a5f", marginBottom: 5 }}>
                    <div>
                      <div style={{ fontSize: 16, color: "#e8ecf1", fontFamily: "var(--mono)", fontWeight: 700, letterSpacing: 0.5 }}>{p.value}</div>
                      <div style={{ display: "flex", gap: 6, marginTop: 3 }}>
                        {p.type && <Badge color="#60a5fa">{p.type}</Badge>}
                        <span style={{ fontSize: 10, color: "#3a5570" }}>via {p.source}</span>
                      </div>
                    </div>
                    <ConfidenceDot confidence={p.confidence} />
                  </div>
                )) : (
                  <div style={{ padding: "8px 12px", background: "#0a101830", borderRadius: 6, border: "1px dashed #1a2332", fontSize: 11, color: "#3a4555" }}>No phone numbers found from public sources</div>
                )}
              </div>

              {/* ADDRESSES */}
              <div style={{ marginBottom: 14 }}>
                <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1.2, color: result.addresses?.length ? "#2dd4bf" : "#3a5570", marginBottom: 6, display: "flex", alignItems: "center", gap: 6 }}>
                  <span style={{ fontSize: 14 }}>{"\uD83C\uDFE0"}</span> Addresses Found {result.addresses?.length ? `(${result.addresses.length})` : ""}
                </div>
                {result.addresses?.length > 0 ? result.addresses.map((a, i) => (
                  <div key={i} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "8px 12px", background: "#0a1018", borderRadius: 8, border: "1px solid #1a2332", marginBottom: 5 }}>
                    <div>
                      <div style={{ fontSize: 13, color: "#e8ecf1", fontWeight: 600 }}>{a.value}</div>
                      <div style={{ display: "flex", gap: 6, marginTop: 3 }}>
                        {a.type && <Badge color="#2dd4bf">{a.type}</Badge>}
                        <span style={{ fontSize: 10, color: "#3a5570" }}>via {a.source}</span>
                      </div>
                    </div>
                    <ConfidenceDot confidence={a.confidence} />
                  </div>
                )) : (
                  <div style={{ padding: "8px 12px", background: "#0a101830", borderRadius: 6, border: "1px dashed #1a2332", fontSize: 11, color: "#3a4555" }}>No additional addresses found beyond known mailing/property</div>
                )}
              </div>

              {/* Emails */}
              {result.emails?.length > 0 && (
                <div style={{ marginBottom: 14 }}>
                  <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1.2, color: "#f97316", marginBottom: 6, display: "flex", alignItems: "center", gap: 6 }}>
                    <span style={{ fontSize: 14 }}>{"\u2709\uFE0F"}</span> Emails ({result.emails.length})
                  </div>
                  {result.emails.map((e, i) => (
                    <div key={i} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "8px 12px", background: "#0a1018", borderRadius: 8, border: "1px solid #1a2332", marginBottom: 5 }}>
                      <div>
                        <div style={{ fontSize: 14, color: "#e8ecf1", fontFamily: "var(--mono)", fontWeight: 600 }}>{e.value}</div>
                        <div style={{ fontSize: 10, color: "#3a5570", marginTop: 2 }}>via {e.source}</div>
                      </div>
                      <ConfidenceDot confidence={e.confidence} />
                    </div>
                  ))}
                </div>
              )}

              {/* Social Media */}
              {result.social_media?.length > 0 && (
                <div style={{ marginBottom: 12 }}>
                  <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a5570", marginBottom: 6, display: "flex", alignItems: "center", gap: 6 }}>
                    <span>{"\uD83C\uDF10"}</span> Social Profiles
                  </div>
                  {result.social_media.map((s, i) => (
                    <div key={i} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "6px 10px", background: "#0a1018", borderRadius: 6, border: "1px solid #1a2332", marginBottom: 4 }}>
                      <div>
                        <div style={{ fontSize: 12, fontWeight: 600, color: "#a78bfa" }}>{s.platform}</div>
                        <div style={{ fontSize: 11, color: "#60a5fa", wordBreak: "break-all" }}>{s.url}</div>
                        <div style={{ fontSize: 10, color: "#3a5570" }}>via {s.source}</div>
                      </div>
                      <ConfidenceDot confidence={s.confidence} />
                    </div>
                  ))}
                </div>
              )}

              {/* Additional Info */}
              {result.additional_info && (result.additional_info.registered_agent || result.additional_info.officers || result.additional_info.business_website || result.additional_info.registered_agent_address || result.additional_info.principal_address) && (
                <div style={{ marginBottom: 14 }}>
                  <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a5570", marginBottom: 6 }}>{"\uD83C\uDFE2"} Entity / Business Details</div>
                  <div style={{ padding: "10px 12px", background: "#0a1018", borderRadius: 8, border: "1px solid #1a2332", fontSize: 12, color: "#8896a8", lineHeight: 1.7 }}>
                    {result.additional_info.registered_agent && <div><span style={{ color: "#60a5fa", fontWeight: 600 }}>Registered Agent:</span> {result.additional_info.registered_agent}</div>}
                    {result.additional_info.registered_agent_address && <div><span style={{ color: "#2dd4bf", fontWeight: 600 }}>Agent Address:</span> {result.additional_info.registered_agent_address}</div>}
                    {result.additional_info.principal_address && <div><span style={{ color: "#2dd4bf", fontWeight: 600 }}>Principal Address:</span> {result.additional_info.principal_address}</div>}
                    {result.additional_info.officers && <div><span style={{ color: "#a78bfa", fontWeight: 600 }}>Officers/Directors:</span> {result.additional_info.officers}</div>}
                    {result.additional_info.business_website && <div><span style={{ color: "#f97316", fontWeight: 600 }}>Website:</span> {result.additional_info.business_website}</div>}
                    {result.additional_info.notes && <div style={{ marginTop: 4, paddingTop: 4, borderTop: "1px solid #1a2332" }}><span style={{ color: "#607080", fontWeight: 600 }}>Notes:</span> {result.additional_info.notes}</div>}
                  </div>
                </div>
              )}

              {/* Search Summary */}
              {result.search_summary && (
                <div style={{ padding: "8px 10px", background: "#1a233215", borderRadius: 6, border: "1px dashed #243044", fontSize: 11, color: "#607080", lineHeight: 1.5 }}>
                  <strong style={{ color: "#8896a8" }}>Agent Summary:</strong> {result.search_summary}
                </div>
              )}

              {/* No results found */}
              {!result.emails?.length && !result.phones?.length && !result.social_media?.length && !result.addresses?.length && (
                <div style={{ padding: "16px", textAlign: "center", color: "#4a5568" }}>
                  <div style={{ fontSize: 24, marginBottom: 8 }}>{"\uD83D\uDD75\uFE0F"}</div>
                  <div style={{ fontSize: 13, fontWeight: 600 }}>No direct contact info found</div>
                  <div style={{ fontSize: 11, marginTop: 4 }}>The agent searched public sources but didn't find verified contacts. Consider using a licensed data provider for deeper skip tracing.</div>
                </div>
              )}
            </div>
          )}

          {/* Idle state */}
          {agentStatus === "idle" && (
            <div style={{ padding: "20px 16px", textAlign: "center", color: "#3a5570" }}>
              <div style={{ fontSize: 28, marginBottom: 6 }}>{"\uD83E\uDD16"}</div>
              <div style={{ fontSize: 12 }}>Click <strong>"Run Skip Trace"</strong> to search public sources</div>
              <div style={{ fontSize: 10, marginTop: 4, color: "#2a3545" }}>Uses Claude AI + web search to find emails, phones, and social profiles</div>
            </div>
          )}
        </div>

        {/* Compliance Note */}
        <div style={{ padding: "10px 12px", background: "#1a233215", borderRadius: 8, border: "1px dashed #243044" }}>
          <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 1, color: "#4a5568", marginBottom: 3 }}>{"\u26A0\uFE0F"} Compliance</div>
          <div style={{ fontSize: 10, color: "#4a5568", lineHeight: 1.5 }}>CAN-SPAM: Obtain consent before commercial email. TCPA: Check DNC registry before calling/texting. All data from public sources only. No people-search scraping.</div>
        </div>
      </div>
    </div>
  );
}

// ──────────────────────────────────────────────────
// BATCH SKIP TRACE MODAL
// ──────────────────────────────────────────────────
function BatchSkipTrace({ leads, onClose, skipCache, setSkipCache }) {
  const [running, setRunning] = useState(false);
  const [currentIdx, setCurrentIdx] = useState(-1);
  const [results, setResults] = useState({});
  const [logs, setLogs] = useState([]);
  const logRef = useRef(null);

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
  }, [logs]);

  const timeNow = () => new Date().toLocaleTimeString("en-US", { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" });

  const runBatch = async () => {
    setRunning(true);
    setResults({});
    setLogs([]);

    for (let i = 0; i < leads.length; i++) {
      const lead = leads[i];
      setCurrentIdx(i);

      // Check cache
      if (skipCache[lead.id]) {
        setLogs((p) => [...p, { type: "info", message: `[${i + 1}/${leads.length}] ${lead.owner} - cached, skipping`, time: timeNow() }]);
        setResults((p) => ({ ...p, [lead.id]: skipCache[lead.id] }));
        continue;
      }

      setLogs((p) => [...p, { type: "search", message: `[${i + 1}/${leads.length}] Searching: ${lead.owner}...`, time: timeNow() }]);

      try {
        const result = await runSkipTraceAgent(lead);
        setResults((p) => ({ ...p, [lead.id]: result }));
        setSkipCache((p) => ({ ...p, [lead.id]: result }));
        const total = (result.emails?.length || 0) + (result.phones?.length || 0) + (result.social_media?.length || 0) + (result.addresses?.length || 0);
        setLogs((p) => [...p, { type: total > 0 ? "found" : "warn", message: `[${i + 1}/${leads.length}] ${lead.owner}: ${total} item(s) - ${result.phones?.length || 0} phones, ${result.addresses?.length || 0} addrs, ${result.emails?.length || 0} emails`, time: timeNow() }]);
      } catch (err) {
        setLogs((p) => [...p, { type: "error", message: `[${i + 1}/${leads.length}] ${lead.owner}: Error - ${err.message}`, time: timeNow() }]);
      }

      // Brief pause between requests
      if (i < leads.length - 1) {
        await new Promise((r) => setTimeout(r, 1000));
      }
    }

    setLogs((p) => [...p, { type: "done", message: `Batch complete. ${leads.length} owners processed.`, time: timeNow() }]);
    setRunning(false);
    setCurrentIdx(-1);
  };

  const totalFound = Object.values(results).reduce((s, r) => s + (r.emails?.length || 0) + (r.phones?.length || 0) + (r.social_media?.length || 0) + (r.addresses?.length || 0), 0);

  return (
    <div style={{ position: "fixed", inset: 0, background: "#000000cc", zIndex: 200, display: "flex", alignItems: "center", justifyContent: "center", padding: 20 }}>
      <div style={{ background: "#0a1018", border: "1px solid #1e3a5f", borderRadius: 14, width: "min(640px, 95vw)", maxHeight: "85vh", display: "flex", flexDirection: "column", overflow: "hidden" }}>
        <div style={{ padding: "16px 20px", borderBottom: "1px solid #1a2332", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div>
            <div style={{ fontSize: 16, fontWeight: 800, color: "#e8ecf1", display: "flex", alignItems: "center", gap: 8 }}>
              {"\uD83E\uDD16"} Batch Skip Trace
              {running && <PulsingDot />}
            </div>
            <div style={{ fontSize: 11, color: "#3a5570", marginTop: 2 }}>{leads.length} leads queued | {totalFound} contacts found</div>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            {!running && (
              <button onClick={runBatch} style={{ padding: "7px 16px", borderRadius: 6, border: "none", background: "linear-gradient(135deg, #2563eb, #1d4ed8)", color: "#fff", fontSize: 12, fontWeight: 700, cursor: "pointer" }}>
                {Object.keys(results).length > 0 ? "\u21BB Re-run All" : "\u25B6 Start Batch"}
              </button>
            )}
            <button onClick={onClose} style={{ background: "none", border: "1px solid #243044", borderRadius: 6, color: "#607080", cursor: "pointer", padding: "5px 10px", fontSize: 13 }}>{"\u2715"}</button>
          </div>
        </div>

        {/* Progress */}
        {running && (
          <div style={{ padding: "8px 20px", background: "#0d1520", borderBottom: "1px solid #1a2332" }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "#607080", marginBottom: 4 }}>
              <span>Processing {currentIdx + 1} of {leads.length}...</span>
              <span>{Math.round(((currentIdx + 1) / leads.length) * 100)}%</span>
            </div>
            <div style={{ height: 4, background: "#1a2332", borderRadius: 2 }}>
              <div style={{ width: `${((currentIdx + 1) / leads.length) * 100}%`, height: "100%", background: "#2563eb", borderRadius: 2, transition: "width 0.3s" }} />
            </div>
          </div>
        )}

        {/* Logs */}
        <div ref={logRef} style={{ flex: 1, overflowY: "auto", padding: "8px 16px", minHeight: 150, maxHeight: 300 }}>
          {logs.length === 0 && (
            <div style={{ padding: 30, textAlign: "center", color: "#3a5570", fontSize: 12 }}>Click "Start Batch" to skip trace all {leads.length} leads</div>
          )}
          {logs.map((entry, i) => (
            <AgentLogEntry key={i} entry={entry} />
          ))}
        </div>

        {/* Results summary table */}
        {Object.keys(results).length > 0 && (
          <div style={{ borderTop: "1px solid #1a2332", padding: "12px 16px", maxHeight: 200, overflowY: "auto" }}>
            <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a5570", marginBottom: 8 }}>Results Summary</div>
            {leads.filter((l) => results[l.id]).map((lead) => {
              const r = results[lead.id];
              const ct = (r.emails?.length || 0) + (r.phones?.length || 0) + (r.social_media?.length || 0);
              return (
                <div key={lead.id} style={{ display: "flex", alignItems: "center", gap: 10, padding: "4px 0", borderBottom: "1px solid #1a233220", fontSize: 12 }}>
                  <span style={{ color: ct > 0 ? "#22c55e" : "#4a5568", width: 16 }}>{ct > 0 ? "\u2705" : "\u2014"}</span>
                  <span style={{ flex: 1, color: "#a0aab4" }}>{lead.owner}</span>
                  <span style={{ fontFamily: "var(--mono)", fontSize: 10, color: "#607080" }}>{r.phones?.length || 0}Ph {r.addresses?.length || 0}Ad {r.emails?.length || 0}Em {r.social_media?.length || 0}So</span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

// ──────────────────────────────────────────────────
// MAIN APP
// ──────────────────────────────────────────────────
export default function App() {
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [absenteeOnly, setAbsenteeOnly] = useState(false);
  const [minScore, setMinScore] = useState(0);
  const [sortBy, setSortBy] = useState("score");
  const [selectedLead, setSelectedLead] = useState(null);
  const [activeTab, setActiveTab] = useState("leads");
  const [showBatch, setShowBatch] = useState(false);
  const [skipCache, setSkipCache] = useState({});
  const [checkedLeads, setCheckedLeads] = useState(new Set());

  const filtered = useMemo(() => {
    let data = [...LEADS_DATA];
    if (search) {
      const s = search.toLowerCase();
      data = data.filter((d) => d.owner.toLowerCase().includes(s) || d.address.toLowerCase().includes(s) || d.parcelId.toLowerCase().includes(s) || d.city.toLowerCase().includes(s));
    }
    if (typeFilter !== "all") data = data.filter((d) => d.propType.includes(typeFilter));
    if (absenteeOnly) data = data.filter((d) => d.absentee);
    data = data.filter((d) => d.score >= minScore);
    if (sortBy === "score") data.sort((a, b) => b.score - a.score);
    else if (sortBy === "assessed") data.sort((a, b) => (b.assessed || 0) - (a.assessed || 0));
    else if (sortBy === "owner") data.sort((a, b) => a.owner.localeCompare(b.owner));
    return data;
  }, [search, typeFilter, absenteeOnly, minScore, sortBy]);

  const toggleCheck = (id) => {
    setCheckedLeads((prev) => {
      const n = new Set(prev);
      n.has(id) ? n.delete(id) : n.add(id);
      return n;
    });
  };

  const toggleAll = () => {
    if (checkedLeads.size === filtered.length) {
      setCheckedLeads(new Set());
    } else {
      setCheckedLeads(new Set(filtered.map((l) => l.id)));
    }
  };

  const totalAssessed = LEADS_DATA.reduce((s, d) => s + (d.assessed || 0), 0);
  const avgScore = Math.round(LEADS_DATA.reduce((s, d) => s + d.score, 0) / LEADS_DATA.length);
  const absenteeCount = LEADS_DATA.filter((d) => d.absentee).length;
  const tracedCount = Object.keys(skipCache).length;

  return (
    <div style={{ "--mono": "'JetBrains Mono', 'SF Mono', 'Cascadia Code', monospace", minHeight: "100vh", background: "#070c14", color: "#c8d0da", fontFamily: "'DM Sans', 'Geist', -apple-system, sans-serif" }}>
      <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700;800;900&display=swap" rel="stylesheet" />

      {/* HEADER */}
      <div style={{ padding: "14px 24px", borderBottom: "1px solid #141e2d", background: "linear-gradient(180deg, #0d1520 0%, #070c14 100%)" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <div style={{ width: 7, height: 7, borderRadius: "50%", background: "#22c55e", boxShadow: "0 0 10px #22c55e60" }} />
              <span style={{ fontSize: 18, fontWeight: 800, letterSpacing: -0.5, color: "#e8ecf1" }}>Lead Aggregator</span>
              <Badge color="#2563eb">+ AI Agent</Badge>
            </div>
            <div style={{ fontSize: 11, color: "#3a4555", marginTop: 1, marginLeft: 15 }}>Fort Myers, FL \u2014 Lee County</div>
          </div>
          <div style={{ display: "flex", gap: 3 }}>
            {["leads", "analytics", "agent"].map((tab) => (
              <button key={tab} onClick={() => setActiveTab(tab)} style={{
                padding: "5px 14px", borderRadius: 6, border: activeTab === tab ? "1px solid #243044" : "1px solid transparent",
                background: activeTab === tab ? "#141e2d" : "transparent", color: activeTab === tab ? "#e8ecf1" : "#4a5568",
                fontSize: 12, fontWeight: 600, cursor: "pointer", textTransform: "capitalize",
              }}>{tab === "agent" ? "\uD83E\uDD16 Agent" : tab}</button>
            ))}
          </div>
        </div>
      </div>

      <div style={{ padding: "16px 24px", maxWidth: 1440, margin: "0 auto" }}>
        {/* STATS */}
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 16 }}>
          <StatCard label="Leads" value={LEADS_DATA.length} sub={`${filtered.length} shown`} accent="#60a5fa" />
          <StatCard label="Avg Score" value={avgScore} accent={avgScore >= 20 ? "#22c55e" : "#eab308"} />
          <StatCard label="Absentee" value={absenteeCount} accent="#f97316" />
          <StatCard label="Portfolio" value={`${(totalAssessed / 1e6).toFixed(1)}M`} accent="#2dd4bf" />
          <StatCard label="Skip Traced" value={tracedCount} sub={`of ${LEADS_DATA.length}`} accent="#a78bfa" />
        </div>

        {/* LEADS TAB */}
        {activeTab === "leads" && (
          <>
            {/* Filters */}
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center", padding: "10px 14px", background: "#0d1520", borderRadius: 8, border: "1px solid #141e2d", marginBottom: 12 }}>
              <input placeholder="Search owner, address, parcel..." value={search} onChange={(e) => setSearch(e.target.value)} style={{ flex: "1 1 180px", padding: "7px 11px", borderRadius: 5, border: "1px solid #243044", background: "#0a1018", color: "#c8d0da", fontSize: 12, outline: "none", minWidth: 140 }} />
              <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} style={{ padding: "7px 10px", borderRadius: 5, border: "1px solid #243044", background: "#0a1018", color: "#8896a8", fontSize: 11 }}>
                <option value="all">All Types</option>
                <option value="residential">Residential</option>
                <option value="commercial">Commercial</option>
                <option value="multi_family">Multi-Family</option>
              </select>
              <select value={sortBy} onChange={(e) => setSortBy(e.target.value)} style={{ padding: "7px 10px", borderRadius: 5, border: "1px solid #243044", background: "#0a1018", color: "#8896a8", fontSize: 11 }}>
                <option value="score">Sort: Score</option>
                <option value="assessed">Sort: Value</option>
                <option value="owner">Sort: Owner</option>
              </select>
              <label style={{ display: "flex", alignItems: "center", gap: 5, fontSize: 11, color: "#607080", cursor: "pointer" }}>
                <input type="checkbox" checked={absenteeOnly} onChange={(e) => setAbsenteeOnly(e.target.checked)} style={{ accentColor: "#f97316" }} />Absentee
              </label>
              <label style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 11, color: "#607080" }}>
                Min:
                <input type="number" value={minScore} onChange={(e) => setMinScore(Number(e.target.value))} min={0} max={100} style={{ width: 40, padding: "3px 5px", borderRadius: 4, border: "1px solid #243044", background: "#0a1018", color: "#c8d0da", fontSize: 11, textAlign: "center" }} />
              </label>
              {checkedLeads.size > 0 && (
                <button onClick={() => { setShowBatch(true); setActiveTab("leads"); }} style={{ padding: "6px 14px", borderRadius: 6, border: "none", background: "linear-gradient(135deg, #7c3aed, #6d28d9)", color: "#fff", fontSize: 11, fontWeight: 700, cursor: "pointer" }}>
                  {"\uD83E\uDD16"} Skip Trace {checkedLeads.size} Selected
                </button>
              )}
              <div style={{ fontSize: 10, color: "#3a4555" }}>{filtered.length} results</div>
            </div>

            {/* Table */}
            <div style={{ overflowX: "auto", borderRadius: 8, border: "1px solid #141e2d" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                <thead>
                  <tr style={{ background: "#0d1520" }}>
                    <th style={{ padding: "8px 10px", textAlign: "center", width: 36 }}>
                      <input type="checkbox" checked={checkedLeads.size === filtered.length && filtered.length > 0} onChange={toggleAll} style={{ accentColor: "#7c3aed" }} />
                    </th>
                    {["Score", "Owner", "Property Address", "Type", "Assessed", "Flags", "Traced", ""].map((h) => (
                      <th key={h} style={{ padding: "8px 12px", textAlign: "left", fontSize: 9, textTransform: "uppercase", letterSpacing: 1.3, color: "#3a4555", borderBottom: "1px solid #141e2d", fontWeight: 700 }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filtered.map((lead, i) => {
                    const cached = skipCache[lead.id];
                    const phoneCount = cached?.phones?.length || 0;
                    const addrCount = cached?.addresses?.length || 0;
                    const emailCount = cached?.emails?.length || 0;
                    const contactCount = phoneCount + addrCount + emailCount + (cached?.social_media?.length || 0);
                    return (
                      <tr key={lead.id} style={{ borderBottom: "1px solid #141e2d08", background: i % 2 === 0 ? "#0a0f18" : "#070c14", transition: "background 0.1s", cursor: "pointer" }}
                        onMouseEnter={(e) => { e.currentTarget.style.background = "#141e2d50"; }}
                        onMouseLeave={(e) => { e.currentTarget.style.background = i % 2 === 0 ? "#0a0f18" : "#070c14"; }}
                      >
                        <td style={{ padding: "8px 10px", textAlign: "center" }} onClick={(e) => { e.stopPropagation(); toggleCheck(lead.id); }}>
                          <input type="checkbox" checked={checkedLeads.has(lead.id)} onChange={() => toggleCheck(lead.id)} style={{ accentColor: "#7c3aed" }} />
                        </td>
                        <td style={{ padding: "8px 12px" }} onClick={() => setSelectedLead(lead)}><ScoreBar score={lead.score} /></td>
                        <td style={{ padding: "8px 12px" }} onClick={() => setSelectedLead(lead)}>
                          <div style={{ fontWeight: 700, color: "#e0e6ed", fontSize: 12 }}>{lead.owner}</div>
                          <div style={{ fontSize: 10, color: "#3a4555" }}>{lead.ownerType} \u00B7 {lead.propCount} prop{lead.propCount > 1 ? "s" : ""}</div>
                        </td>
                        <td style={{ padding: "8px 12px" }} onClick={() => setSelectedLead(lead)}>
                          <div style={{ color: "#a0aab4", fontSize: 12 }}>{lead.address}</div>
                          <div style={{ fontSize: 10, color: "#3a4555" }}>{lead.city}, {lead.state} {lead.zip}</div>
                        </td>
                        <td style={{ padding: "8px 12px" }} onClick={() => setSelectedLead(lead)}>
                          <Badge color={lead.propType.includes("commercial") ? "#e879f9" : lead.propType.includes("multi") ? "#a78bfa" : "#60a5fa"}>
                            {lead.propType.replace(/^(residential_|commercial_)/, "").replace(/_/g, " ")}
                          </Badge>
                        </td>
                        <td style={{ padding: "8px 12px", fontFamily: "var(--mono)", fontSize: 11, color: "#607080" }} onClick={() => setSelectedLead(lead)}>{fmtUSD(lead.assessed)}</td>
                        <td style={{ padding: "8px 12px" }} onClick={() => setSelectedLead(lead)}>
                          <div style={{ display: "flex", gap: 3, flexWrap: "wrap" }}>
                            {lead.absentee && <Badge color="#f97316">ABS</Badge>}
                            {lead.multiProp && <Badge color="#a78bfa">MUL</Badge>}
                            {lead.recentPurchase && <Badge color="#fbbf24">NEW</Badge>}
                          </div>
                        </td>
                        <td style={{ padding: "8px 12px" }} onClick={() => setSelectedLead(lead)}>
                          {cached ? (
                            contactCount > 0 ? (
                              <div style={{ display: "flex", gap: 3, flexWrap: "wrap" }}>
                                {phoneCount > 0 && <Badge color="#22c55e">{phoneCount}{"\uD83D\uDCDE"}</Badge>}
                                {addrCount > 0 && <Badge color="#2dd4bf">{addrCount}{"\uD83C\uDFE0"}</Badge>}
                                {emailCount > 0 && <Badge color="#f97316">{emailCount}{"\u2709"}</Badge>}
                              </div>
                            ) : (
                              <Badge color="#4a5568" bg="#141e2d">0 found</Badge>
                            )
                          ) : (
                            <span style={{ fontSize: 10, color: "#2a3545" }}>\u2014</span>
                          )}
                        </td>
                        <td style={{ padding: "8px 12px", color: "#243044", fontSize: 14 }} onClick={() => setSelectedLead(lead)}>{"\u2192"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </>
        )}

        {/* ANALYTICS TAB */}
        {activeTab === "analytics" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
            <div style={{ background: "#0d1520", border: "1px solid #141e2d", borderRadius: 10, padding: 18 }}>
              <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a4555", marginBottom: 14 }}>Score Distribution</div>
              <div style={{ display: "flex", alignItems: "flex-end", gap: 6, height: 140 }}>
                {[
                  { range: "0", count: LEADS_DATA.filter((d) => d.score === 0).length, color: "#374151" },
                  { range: "1-15", count: LEADS_DATA.filter((d) => d.score > 0 && d.score <= 15).length, color: "#f97316" },
                  { range: "16-25", count: LEADS_DATA.filter((d) => d.score > 15 && d.score <= 25).length, color: "#eab308" },
                  { range: "26-40", count: LEADS_DATA.filter((d) => d.score > 25 && d.score <= 40).length, color: "#22c55e" },
                  { range: "41+", count: LEADS_DATA.filter((d) => d.score > 40).length, color: "#2dd4bf" },
                ].map(({ range, count, color }) => (
                  <div key={range} style={{ flex: 1, textAlign: "center" }}>
                    <div style={{ height: `${Math.max((count / LEADS_DATA.length) * 120, 4)}px`, background: color, borderRadius: "3px 3px 0 0" }} />
                    <div style={{ fontSize: 9, color: "#4a5568", marginTop: 5 }}>{range}</div>
                    <div style={{ fontSize: 13, fontWeight: 700, color, fontFamily: "var(--mono)" }}>{count}</div>
                  </div>
                ))}
              </div>
            </div>
            <div style={{ background: "#0d1520", border: "1px solid #141e2d", borderRadius: 10, padding: 18 }}>
              <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a4555", marginBottom: 14 }}>Property Types</div>
              {["residential", "commercial", "multi_family"].map((type) => {
                const count = LEADS_DATA.filter((d) => d.propType.includes(type)).length;
                const pct = (count / LEADS_DATA.length) * 100;
                const color = type === "commercial" ? "#e879f9" : type === "multi_family" ? "#a78bfa" : "#60a5fa";
                return (
                  <div key={type} style={{ marginBottom: 10 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "#8896a8", marginBottom: 3 }}>
                      <span style={{ textTransform: "capitalize" }}>{type.replace("_", "-")}</span>
                      <span style={{ fontFamily: "var(--mono)", color }}>{count} ({pct.toFixed(0)}%)</span>
                    </div>
                    <div style={{ height: 5, background: "#141e2d", borderRadius: 3 }}>
                      <div style={{ width: `${pct}%`, height: "100%", background: color, borderRadius: 3 }} />
                    </div>
                  </div>
                );
              })}
            </div>
            <div style={{ background: "#0d1520", border: "1px solid #141e2d", borderRadius: 10, padding: 18, gridColumn: "1 / -1" }}>
              <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a4555", marginBottom: 14 }}>Top Owners by Portfolio</div>
              {Object.entries(LEADS_DATA.reduce((acc, d) => { acc[d.owner] = (acc[d.owner] || 0) + (d.assessed || 0); return acc; }, {}))
                .sort((a, b) => b[1] - a[1]).slice(0, 5).map(([owner, total], i) => (
                  <div key={owner} style={{ display: "flex", alignItems: "center", gap: 10, padding: "6px 0", borderBottom: "1px solid #141e2d" }}>
                    <span style={{ fontFamily: "var(--mono)", fontSize: 11, color: "#3a4555", width: 18 }}>#{i + 1}</span>
                    <span style={{ flex: 1, fontSize: 12, fontWeight: 600, color: "#c8d0da" }}>{owner}</span>
                    <span style={{ fontFamily: "var(--mono)", fontSize: 12, color: "#2dd4bf" }}>{fmtUSD(total)}</span>
                  </div>
                ))}
            </div>
          </div>
        )}

        {/* AGENT TAB */}
        {activeTab === "agent" && (
          <div>
            <div style={{ background: "linear-gradient(135deg, #0c1a2e 0%, #0d1520 100%)", border: "1px solid #1e3a5f", borderRadius: 12, padding: 24, marginBottom: 16 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
                <span style={{ fontSize: 32 }}>{"\uD83E\uDD16"}</span>
                <div>
                  <div style={{ fontSize: 20, fontWeight: 800, color: "#e8ecf1" }}>AI Skip Trace Agent</div>
                  <div style={{ fontSize: 12, color: "#3a5570" }}>Powered by Claude + Web Search | Finds emails, phones, social profiles from public sources</div>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 12, marginBottom: 16 }}>
                <div style={{ padding: "14px 16px", background: "#0a1018", borderRadius: 8, border: "1px solid #1a2332" }}>
                  <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a5570", marginBottom: 4 }}>How It Works</div>
                  <div style={{ fontSize: 12, color: "#8896a8", lineHeight: 1.6 }}>
                    1. Select leads from the table (checkbox)<br />
                    2. Click "Skip Trace Selected" or use batch mode<br />
                    3. Agent searches public web sources<br />
                    4. Results cached and shown in lead detail
                  </div>
                </div>
                <div style={{ padding: "14px 16px", background: "#0a1018", borderRadius: 8, border: "1px solid #1a2332" }}>
                  <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a5570", marginBottom: 4 }}>Sources Used</div>
                  <div style={{ fontSize: 12, color: "#8896a8", lineHeight: 1.6 }}>
                    {"\u2022"} FL Sunbiz (entity registry)<br />
                    {"\u2022"} LinkedIn (professional profiles)<br />
                    {"\u2022"} Business directories & websites<br />
                    {"\u2022"} Public records & news articles
                  </div>
                </div>
                <div style={{ padding: "14px 16px", background: "#0a1018", borderRadius: 8, border: "1px solid #1a2332" }}>
                  <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a5570", marginBottom: 4 }}>Compliance</div>
                  <div style={{ fontSize: 12, color: "#8896a8", lineHeight: 1.6 }}>
                    {"\u2022"} No people-search scraping<br />
                    {"\u2022"} Public sources only<br />
                    {"\u2022"} Confidence scores on all data<br />
                    {"\u2022"} CAN-SPAM / TCPA reminders
                  </div>
                </div>
              </div>

              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <button onClick={() => { setCheckedLeads(new Set(LEADS_DATA.filter((l) => l.score >= 15).map((l) => l.id))); setActiveTab("leads"); }}
                  style={{ padding: "9px 20px", borderRadius: 8, border: "none", background: "linear-gradient(135deg, #2563eb, #1d4ed8)", color: "#fff", fontSize: 13, fontWeight: 700, cursor: "pointer" }}>
                  Select High-Score Leads (15+)
                </button>
                <button onClick={() => { setShowBatch(true); }}
                  style={{ padding: "9px 20px", borderRadius: 8, border: "1px solid #1e3a5f", background: "#0c1a2e", color: "#60a5fa", fontSize: 13, fontWeight: 700, cursor: "pointer" }}
                  disabled={checkedLeads.size === 0}
                >
                  {"\uD83E\uDD16"} Batch Skip Trace ({checkedLeads.size} selected)
                </button>
              </div>
            </div>

            {/* Cached results */}
            {Object.keys(skipCache).length > 0 && (
              <div style={{ background: "#0d1520", border: "1px solid #141e2d", borderRadius: 10, padding: 18 }}>
                <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1.2, color: "#3a4555", marginBottom: 12 }}>Cached Skip Trace Results ({Object.keys(skipCache).length})</div>
                {LEADS_DATA.filter((l) => skipCache[l.id]).map((lead) => {
                  const r = skipCache[lead.id];
                  return (
                    <div key={lead.id} style={{ padding: "10px 12px", background: "#0a1018", borderRadius: 8, border: "1px solid #1a2332", marginBottom: 8 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                        <div style={{ fontWeight: 700, color: "#e0e6ed", fontSize: 13 }}>{lead.owner}</div>
                        <button onClick={() => setSelectedLead(lead)} style={{ fontSize: 10, color: "#60a5fa", background: "none", border: "1px solid #243044", borderRadius: 4, padding: "2px 8px", cursor: "pointer" }}>View Detail</button>
                      </div>
                      <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                        {r.phones?.map((p, i) => <Badge key={`p${i}`} color="#22c55e">{"\uD83D\uDCDE"} {p.value}</Badge>)}
                        {r.addresses?.map((a, i) => <Badge key={`a${i}`} color="#2dd4bf">{"\uD83C\uDFE0"} {a.value.length > 40 ? a.value.substring(0, 40) + "..." : a.value}</Badge>)}
                        {r.emails?.map((e, i) => <Badge key={`e${i}`} color="#f97316">{"\u2709"} {e.value}</Badge>)}
                        {r.social_media?.map((s, i) => <Badge key={`s${i}`} color="#a78bfa">{s.platform}</Badge>)}
                        {!r.emails?.length && !r.phones?.length && !r.social_media?.length && !r.addresses?.length && <span style={{ fontSize: 11, color: "#3a4555" }}>No contacts found</span>}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>

      {/* SLIDE-OVER DETAIL PANEL */}
      {selectedLead && (
        <>
          <div onClick={() => setSelectedLead(null)} style={{ position: "fixed", inset: 0, background: "#00000070", zIndex: 99 }} />
          <SkipTracePanel lead={selectedLead} onClose={() => setSelectedLead(null)} skipCache={skipCache} setSkipCache={setSkipCache} />
        </>
      )}

      {/* BATCH MODAL */}
      {showBatch && (
        <BatchSkipTrace
          leads={LEADS_DATA.filter((l) => checkedLeads.has(l.id))}
          onClose={() => setShowBatch(false)}
          skipCache={skipCache}
          setSkipCache={setSkipCache}
        />
      )}
    </div>
  );
}
