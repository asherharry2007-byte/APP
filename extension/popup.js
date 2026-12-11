const API_BASE_URL = "http://127.0.0.1:8000";
const API_URL = `${API_BASE_URL}/api/reviews/predict`;
const SAVE_URL = `${API_BASE_URL}/api/reviews/save-scan`;
const INTEL_URL = `${API_BASE_URL}/api/reviews/page-intelligence`;
const DASHBOARD_URL = "http://localhost:3000";

// Views & Tabs
const tabPageScan = document.getElementById("tabPageScan");
const tabSingleCheck = document.getElementById("tabSingleCheck");
const pageScanView = document.getElementById("pageScanView");
const singleCheckView = document.getElementById("singleCheckView");

// Controls
const reviewInput = document.getElementById("reviewInput");
const analyzeBtn = document.getElementById("analyzeBtn");
const extractBtn = document.getElementById("extractBtn");
const deepPhishBtn = document.getElementById("deepPhishBtn");
const downloadBtn = document.getElementById("downloadBtn");

// Status & Sections
const loading = document.getElementById("loading");
const loadingText = document.getElementById("loadingText");
const errorMessage = document.getElementById("errorMessage");
const resultSection = document.getElementById("resultSection");
const batchSection = document.getElementById("batchSection");
const sourceTag = document.getElementById("sourceTag");
const siteSafetyBadge = document.getElementById("siteSafetyBadge");
const siteSafetyText = document.getElementById("siteSafetyText");

let batchData = [];
let activeFilter = "all";

// ==========================================
// TAB NAVIGATION
// ==========================================

function switchTab(target) {
    clearBanner();
    const isPageTab = target === "page";
    tabPageScan.classList.toggle("active", isPageTab);
    tabSingleCheck.classList.toggle("active", !isPageTab);
    pageScanView.classList.toggle("hidden", !isPageTab);
    singleCheckView.classList.toggle("hidden", isPageTab);
}

tabPageScan.addEventListener("click", () => switchTab("page"));
tabSingleCheck.addEventListener("click", () => switchTab("single"));

// ==========================================
// CLEAN PRODUCT TITLE EXTRACTOR
// ==========================================

function extractCleanProductName(tab) {
    let title = (tab && tab.title) ? tab.title : "";

    title = title
        .replace(/^Amazon\.[a-z.]+\s*:\s*Customer reviews\s*:\s*/i, "")
        .replace(/^(Amazon|Flipkart|Myntra|Ajio|Nykaa|Meesho|Croma)[a-z.]*\s*:\s*/i, "")
        .replace(/^Buy\s+/i, "")
        .replace(/\s*[-–—]\s*Google Maps.*$/i, "")
        .replace(/\s*[:|\-–—]\s*(Amazon|Flipkart|Myntra|Ajio|Nykaa|Trustpilot).*$/i, "")
        .replace(/\s+Online at Best Price.*$/i, "")
        .trim();

    if (title && !/^https?:\/\//i.test(title) && title.length >= 3) {
        return title;
    }

    try {
        const u = new URL(tab.url);
        const slug = u.pathname
            .split("/")
            .filter(seg => seg && seg.length > 4 && !/^(dp|gp|product|product-reviews|p|buy|reviews|s|search)$/i.test(seg) && !/^[A-Z0-9]{10}$/.test(seg))[0];
        if (slug) {
            return decodeURIComponent(slug).replace(/[-_+]+/g, " ").trim();
        }
        return u.hostname.replace(/^www\./, "");
    } catch {
        return "Scanned Product";
    }
}

// ==========================================
// HELPERS
// ==========================================

function showError(message) {
    errorMessage.className = "banner error";
    errorMessage.textContent = message;
    errorMessage.classList.remove("hidden");
}

function showSuccess(message) {
    errorMessage.className = "banner success";
    errorMessage.textContent = message;
    errorMessage.classList.remove("hidden");
}

function clearBanner() {
    errorMessage.classList.add("hidden");
}

function setLoading(active, text = "Scanning page reviews...") {
    loadingText.textContent = text;
    loading.classList.toggle("hidden", !active);
    analyzeBtn.disabled = active;
    extractBtn.disabled = active;
}

async function predictReview(reviewText) {
    const response = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ review: reviewText })
    });

    if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || "Prediction API failed.");
    }

    return await response.json();
}

// ==========================================
// INSTANT WEBSITE SCAM / PHISHING CHECK (WORKS EVEN WITH 0 REVIEWS)
// ==========================================

async function checkSiteSafetyImmediately(tab, urgencyTimer = false) {
    if (!tab || !tab.url || !/^https?:\/\//i.test(tab.url)) {
        return null;
    }

    const productName = extractCleanProductName(tab);

    try {
        const res = await fetch(INTEL_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                product_name: productName,
                product_url: tab.url,
                current_price: "",
                displayed_rating: null,
                urgency_timer_detected: urgencyTimer,
                reviews: []
            })
        });

        if (!res.ok) return null;
        const intel = await res.json();
        const phishing = intel.phishing || {};

        siteSafetyBadge.className = "status-badge";
        if (phishing.risk_level === "Phishing Risk") {
            siteSafetyBadge.classList.add("danger");
            siteSafetyText.textContent = "FISHY SITE";
            const reasonText = (phishing.reasons || []).join(" · ");
            showError(`${phishing.status}: ${reasonText}`);
        } else if (phishing.risk_level === "Caution") {
            siteSafetyBadge.classList.add("warn");
            siteSafetyText.textContent = "UNVERIFIED SITE";
            const reasonText = (phishing.reasons || []).join(" · ");
            showError(`${phishing.status}: ${reasonText}`);
        } else {
            siteSafetyText.textContent = phishing.status
                ? phishing.status.replace("Verified ", "")
                : "SAFE SITE";
        }

        return intel;
    } catch {
        return null;
    }
}

// ==========================================
// SINGLE REVIEW ANALYSIS
// ==========================================

analyzeBtn.addEventListener("click", async () => {
    const review = reviewInput.value.trim();
    clearBanner();
    resultSection.classList.add("hidden");

    if (!review) {
        showError("Please paste a customer review first.");
        return;
    }

    setLoading(true, "Analyzing review...");

    try {
        const data = await predictReview(review);
        displaySingleResult(data);
    } catch {
        showError("Could not connect to ReviewShield API. Make sure FastAPI is running.");
    } finally {
        setLoading(false);
    }
});

function displaySingleResult(data) {
    resultSection.classList.remove("hidden");

    const prediction = data.prediction;
    const card = document.getElementById("predictionCard");
    const langBadge = document.getElementById("langBadge");

    document.getElementById("prediction").textContent = prediction;

    const aiTag = data.author_type === "AI-Prompted"
        ? ` · 🤖 AI-Prompted (${data.ai_probability}%)`
        : ` · ✍️ Human (${Math.round(100 - (data.ai_probability || 15))}%)`;

    document.getElementById("confidence").textContent =
        `Confidence: ${data.confidence}%${aiTag}`;

    if (data.translation_applied && data.language) {
        langBadge.textContent = `🌐 ${data.language} → EN`;
        langBadge.classList.remove("hidden");
    } else {
        langBadge.classList.add("hidden");
    }

    const genuine = data.probabilities.genuine;
    const deceptive = data.probabilities.deceptive;

    document.getElementById("genuineProb").textContent = `${genuine}%`;
    document.getElementById("deceptiveProb").textContent = `${deceptive}%`;
    document.getElementById("genuineBar").style.width = `${genuine}%`;
    document.getElementById("deceptiveBar").style.width = `${deceptive}%`;

    card.classList.toggle("deceptive", prediction === "Deceptive");
}

// ==========================================
// FILTERABLE REVIEW LIST RENDERER
// ==========================================

function renderBatchList() {
    const resultsContainer = document.getElementById("batchResults");
    resultsContainer.replaceChildren();

    const filtered = activeFilter === "all"
        ? batchData
        : batchData.filter(item => item.prediction === activeFilter);

    filtered.forEach(item => {
        const row = document.createElement("div");
        row.className = "batch-item";

        const header = document.createElement("div");
        header.className = "batch-item-header";

        const nameSpan = document.createElement("span");
        nameSpan.className = "reviewer-tag";
        nameSpan.textContent = item.author_type === "AI-Prompted"
            ? `${item.reviewer_name || "Reviewer"} · 🤖 AI (${item.ai_probability}%)`
            : (item.reviewer_name || "Reviewer");

        const pill = document.createElement("span");
        const isGenuine = item.prediction === "Genuine";
        pill.className = `pred-pill ${isGenuine ? "genuine" : "deceptive"}`;
        pill.textContent = `${item.prediction} · ${item.confidence}%`;

        header.appendChild(nameSpan);
        header.appendChild(pill);

        const body = document.createElement("div");
        body.className = "batch-item-text";
        body.textContent = item.review.length > 115
            ? item.review.substring(0, 115) + "..."
            : item.review;

        row.appendChild(header);
        row.appendChild(body);
        resultsContainer.appendChild(row);
    });
}

document.querySelectorAll(".filter-chip").forEach(chip => {
    chip.addEventListener("click", () => {
        document.querySelectorAll(".filter-chip").forEach(c => c.classList.remove("active"));
        chip.classList.add("active");
        activeFilter = chip.dataset.filter;
        renderBatchList();
    });
});

// ==========================================
// RENDER PHISHING, PROS/CONS & PRICE-AWARE STORES
// ==========================================

function renderPageIntelligence(intel, hasReviews = true) {
    const phishing = intel.phishing || {};
    const insights = intel.insights || {};
    const stores = intel.recommendations || [];

    siteSafetyBadge.className = "status-badge";
    if (phishing.risk_level === "Phishing Risk") {
        siteSafetyBadge.classList.add("danger");
        siteSafetyText.textContent = "FISHY SITE";
    } else if (phishing.risk_level === "Caution") {
        siteSafetyBadge.classList.add("warn");
        siteSafetyText.textContent = "UNVERIFIED SITE";
    } else {
        siteSafetyText.textContent = phishing.status ? phishing.status.replace("Verified ", "") : "SAFE SITE";
    }

    const ratingBadge = document.getElementById("trueRatingBadge");
    if (hasReviews && insights.adjusted_rating) {
        const disp = insights.displayed_rating ? `${insights.displayed_rating}★ → ` : "";
        ratingBadge.textContent = `${disp}True: ${insights.adjusted_rating}★`;
        ratingBadge.classList.remove("hidden");
    } else {
        ratingBadge.classList.add("hidden");
    }

    const insightsBox = document.getElementById("insightsBox");
    const prosList = document.getElementById("prosList");
    const consList = document.getElementById("consList");
    prosList.replaceChildren();
    consList.replaceChildren();

    (insights.pros || []).forEach(p => {
        const span = document.createElement("span");
        span.className = "insight-tag pro";
        span.textContent = p;
        prosList.appendChild(span);
    });

    (insights.cons || []).forEach(c => {
        const span = document.createElement("span");
        span.className = "insight-tag con";
        span.textContent = c;
        consList.appendChild(span);
    });

    const burstNote = document.getElementById("burstNote");
    if (hasReviews && insights.burst_detected) {
        burstNote.textContent = `🚨 ${insights.burst_note}`;
        burstNote.classList.remove("hidden");
    } else {
        burstNote.classList.add("hidden");
    }

    const storeLinks = document.getElementById("storeLinks");
    storeLinks.replaceChildren();

    stores.forEach(st => {
        const a = document.createElement("a");
        a.className = "store-link-btn";
        a.href = st.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";

        const title = document.createElement("strong");
        title.textContent = `↗ ${st.store}`;

        const sub = document.createElement("span");
        sub.textContent = st.tag;

        a.appendChild(title);
        a.appendChild(sub);
        storeLinks.appendChild(a);
    });

    insightsBox.classList.remove("hidden");

    if (phishing.risk_level === "Phishing Risk" || phishing.risk_level === "Caution") {
        const reasonText = (phishing.reasons || []).join(" · ");
        showError(`${phishing.status}: ${reasonText}`);
    }
}

// ==========================================
// PAGE EXTRACTION + BATCH ANALYSIS
// ==========================================

async function sendMessageWithAutoInject(tabId, message) {
    try {
        return await chrome.tabs.sendMessage(tabId, message);
    } catch {
        await chrome.scripting.executeScript({
            target: { tabId },
            files: ["content.js"]
        });
        return await chrome.tabs.sendMessage(tabId, message);
    }
}

extractBtn.addEventListener("click", async () => {
    clearBanner();
    batchSection.classList.add("hidden");
    document.getElementById("insightsBox").classList.add("hidden");
    setLoading(true, "Checking website safety & extracting reviews...");

    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

        if (
            !tab ||
            !tab.id ||
            !tab.url ||
            tab.url.startsWith("chrome://") ||
            tab.url.startsWith("edge://") ||
            tab.url.startsWith("about:")
        ) {
            throw new Error("Open a website, store, or Google Maps place page first.");
        }

        let response = null;
        try {
            response = await sendMessageWithAutoInject(tab.id, {
                action: "EXTRACT_REVIEWS",
                forceRefresh: true
            });
        } catch {
            response = null;
        }

        const urgencyTimer = Boolean(response && response.urgency_timer_detected);

        // If the page has NO reviews (common on scam/phishing sites), still run full phishing & store safety audit!
        if (!response || !response.reviews || response.reviews.length === 0) {
            const intel = await checkSiteSafetyImmediately(tab, urgencyTimer);
            if (intel) {
                renderPageIntelligence(intel, false);
                if (intel.phishing && intel.phishing.risk_level === "Safe") {
                    showError("Verified website, but no customer reviews were found on this page.");
                }
            } else {
                showError("No reviews found on this page, and could not reach ReviewShield API.");
            }
            return;
        }

        const reviews = response.reviews.slice(0, 30).map(item =>
            typeof item === "string"
                ? { text: item, reviewer_name: "Anonymous", reviewer_id: "", review_date: "" }
                : item
        );

        const source = response.source || "Web";
        const priceLabel = response.current_price ? ` · ${response.current_price}` : "";
        sourceTag.textContent = `${source}${priceLabel}`;

        setLoading(true, `Analyzing ${reviews.length} reviews (${source})...`);
        await analyzeBatch(reviews, tab, source, response);
    } catch (error) {
        showError(error.message);
    } finally {
        setLoading(false);
    }
});

async function analyzeBatch(reviews, tab, source, extractMeta = {}) {
    batchData = [];
    let genuineCount = 0;
    let deceptiveCount = 0;

    batchSection.classList.remove("hidden");
    const verdictBanner = document.getElementById("verdictBanner");
    verdictBanner.className = "verdict-card";
    document.getElementById("verdictTitle").textContent = "Analyzing...";

    const BATCH_SIZE = 5;

    for (let start = 0; start < reviews.length; start += BATCH_SIZE) {
        const chunk = reviews.slice(start, start + BATCH_SIZE);
        const chunkResults = await Promise.allSettled(
            chunk.map(item => predictReview(item.text))
        );

        chunkResults.forEach((outcome, idx) => {
            if (outcome.status !== "fulfilled") return;

            const result = outcome.value;
            const revObj = chunk[idx];

            batchData.push({
                review: revObj.text,
                reviewer_name: revObj.reviewer_name || "Anonymous",
                reviewer_id: revObj.reviewer_id || "",
                review_date: revObj.review_date || "",
                prediction: result.prediction,
                confidence: result.confidence,
                ai_probability: result.ai_probability || 15,
                author_type: result.author_type || "Human-Written"
            });

            if (result.prediction === "Genuine") genuineCount++;
            else deceptiveCount++;
        });

        const total = batchData.length;
        document.getElementById("totalCount").textContent = total;
        document.getElementById("genuineCount").textContent = genuineCount;
        document.getElementById("deceptiveCount").textContent = deceptiveCount;

        if (total > 0) {
            const genPct = Math.round((genuineCount / total) * 100);
            document.getElementById("batchGenuineBar").style.width = `${genPct}%`;
            document.getElementById("batchDeceptiveBar").style.width = `${100 - genPct}%`;
        }

        renderBatchList();
    }

    if (batchData.length === 0) {
        throw new Error("Unable to analyze extracted reviews. Check FastAPI.");
    }

    downloadBtn.classList.remove("hidden");

    const productName = extractCleanProductName(tab);

    const payloadReviews = batchData.map(item => {
        let confidence = Number(item.confidence);
        if (confidence > 1) confidence = confidence / 100;
        return {
            review: item.review,
            reviewer_name: item.reviewer_name,
            reviewer_id: item.reviewer_id,
            review_date: item.review_date,
            prediction: item.prediction,
            confidence
        };
    });

    try {
        const [saveRes, intelRes] = await Promise.all([
            fetch(SAVE_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    product_name: productName,
                    product_url: tab.url,
                    reviews: payloadReviews
                })
            }),
            fetch(INTEL_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    product_name: productName,
                    product_url: tab.url,
                    current_price: extractMeta.current_price || "",
                    displayed_rating: extractMeta.displayed_rating || null,
                    urgency_timer_detected: Boolean(extractMeta.urgency_timer_detected),
                    reviews: payloadReviews
                })
            })
        ]);

        const savedData = await saveRes.json();
        const intelData = await intelRes.json();

        renderPageIntelligence(intelData, true);

        const verdict = savedData.recommendation || "Recommended";
        document.getElementById("verdictTitle").textContent = verdict;
        if (verdict === "Proceed with Caution") {
            verdictBanner.classList.add("warn");
        } else if (verdict.includes("Not Recommended") || verdict.includes("Avoid") || savedData.collusion_detected) {
            verdictBanner.classList.add("danger");
        }

        if (savedData.collusion_detected) {
            showError(`🚨 COLLUSION / PR SURGE: ${savedData.collusion_summary}`);
        } else if (intelData.phishing && intelData.phishing.risk_level === "Safe") {
            showSuccess(`Verified store · Saved to history · No PR surge detected.`);
        }
    } catch (error) {
        console.error("Post-scan intelligence failed:", error);
        showError("Analysis finished, but saving/intelligence check failed.");
    }
}

// ==========================================
// CSV EXPORT & AUTO-SCAN ON OPEN
// ==========================================

downloadBtn.addEventListener("click", () => {
    if (batchData.length === 0) return;

    const escapeCSV = val => `"${String(val).replace(/"/g, '""')}"`;
    const rows = [
        ["Reviewer", "Date", "Review", "Prediction", "Confidence", "Authorship", "AI_Probability"],
        ...batchData.map(i => [
            i.reviewer_name,
            i.review_date,
            i.review,
            i.prediction,
            i.confidence,
            i.author_type,
            i.ai_probability
        ])
    ];

    const csv = rows.map(r => r.map(escapeCSV).join(",")).join("\n");
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");
    link.href = url;
    link.download = "reviewshield_scan.csv";
    link.click();
    URL.revokeObjectURL(url);
});

if (deepPhishBtn) {
    deepPhishBtn.addEventListener("click", async () => {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        if (tab && tab.url && /^https?:\/\//i.test(tab.url)) {
            chrome.tabs.create({ url: `${DASHBOARD_URL}/?scan=${encodeURIComponent(tab.url)}` });
        } else {
            chrome.tabs.create({ url: DASHBOARD_URL });
        }
    });
}

document.addEventListener("DOMContentLoaded", async () => {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab || !tab.url) return;

    // Always run instant domain & phishing safety check on every website open
    await checkSiteSafetyImmediately(tab, false);

    const isTargetPage =
        /(\/dp\/|\/gp\/product\/|\/product-reviews\/|\/portal\/customer-reviews\/|\/p\/|\/product\/|\/buy\/|\/reviews\/|\/maps\/place\/|trustpilot\.com\/review\/)/i.test(tab.url);

    if (isTargetPage) {
        switchTab("page");
        extractBtn.click();
    } else {
        switchTab("single");
    }
});