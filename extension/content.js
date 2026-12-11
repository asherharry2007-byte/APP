// ============================================================================
// REVIEWSHIELD — FLOATING AI SHOPPING ASSISTANT & PRODUCT SPEC EXTRACTOR
// ============================================================================

(() => {
    if (window.__REVIEWSHIELD_FLOATING_LOADED__) return;
    if (window.top !== window.self) return;
    window.__REVIEWSHIELD_FLOATING_LOADED__ = true;

    const API_BASE = "http://127.0.0.1:8000";
    const PREDICT_URL = `${API_BASE}/api/reviews/predict`;
    const SAVE_URL = `${API_BASE}/api/reviews/save-scan`;
    const INTEL_URL = `${API_BASE}/api/reviews/page-intelligence`;
    const CHAT_URL = `${API_BASE}/api/reviews/product-chat`;
    const DASHBOARD_URL = "http://localhost:3000";

    async function apiPostJson(url, payload) {
        if (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.sendMessage) {
            const resp = await chrome.runtime.sendMessage({
                type: "API_FETCH",
                url,
                options: {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                }
            });
            if (!resp || !resp.ok) {
                throw new Error((resp && resp.error) || `HTTP ${(resp && resp.status) || 0}`);
            }
            return JSON.parse(resp.body);
        }
        const res = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return await res.json();
    }

    let lastScannedUrl = "";
    let currentReviews = [];
    let currentIntel = null;
    let currentSaveData = null;
    let currentMeta = {};
    let isPanelOpen = false;
    let isScanning = false;

    // ========================================================================
    // 1. TEXT, TITLE & PRODUCT SPECIFICATION EXTRACTORS
    // ========================================================================

    function cleanText(raw) {
        return (raw || "")
            .replace(/\s+/g, " ")
            .replace(/^(read more|show more|verified purchase|helpful|report)\s*/i, "")
            .trim();
    }

    function getCleanProductName() {
        const h1Selectors = [
            "#productTitle",
            "span.VU-ZEz",
            "span.B_NuCI",
            "h1.pdp-title",
            "h1.pdp-name",
            "h1"
        ];
        for (const sel of h1Selectors) {
            const el = document.querySelector(sel);
            const txt = cleanText(el ? el.textContent : "");
            if (txt.length >= 5 && txt.length <= 200) {
                return txt;
            }
        }

        let title = document.title || "";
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
        return window.location.hostname.replace(/^www\./, "");
    }

    function extractProductSpecs() {
        const lines = [];
        const seen = new Set();

        const specSelectors = [
            "#feature-bullets ul li span.a-list-item",
            "#productOverview_feature_div tr",
            "#productDetails_techSpec_section_1 tr",
            "div._2418kt ul li",
            "div.xFVion ul li",
            "table._14cfVK tr",
            "div.pdp-productDescriptorsContainer li",
            "div.index-row",
            '[itemprop="description"]'
        ];

        specSelectors.forEach(sel => {
            document.querySelectorAll(sel).forEach(el => {
                const txt = cleanText(el.textContent);
                if (txt.length >= 8 && txt.length <= 260 && !seen.has(txt)) {
                    seen.add(txt);
                    lines.push(txt);
                }
            });
        });

        if (lines.length === 0) {
            const metaDesc = document.querySelector('meta[name="description"]');
            if (metaDesc && metaDesc.content) {
                lines.push(cleanText(metaDesc.content));
            }
        }

        return lines.slice(0, 15).join("\n");
    }

    function addUniqueReview(list, seen, item, minLen = 15) {
        const text = cleanText(typeof item === "string" ? item : item.text);
        if (text.length >= minLen && text.length <= 5000 && !seen.has(text)) {
            seen.add(text);
            list.push({
                text,
                reviewer_name: cleanText(item.reviewer_name || "") || "Anonymous",
                reviewer_id: (item.reviewer_id || "").trim(),
                review_date: cleanText(item.review_date || "")
            });
        }
    }

    // ========================================================================
    // 2. UNIVERSAL E-COMMERCE & MAPS EXTRACTOR
    // ========================================================================

    function extractPageSignals() {
        let displayedRating = null;
        let currentPrice = "";

        const ratingSelectors = [
            '[data-hook="rating-out-of-text"]',
            'span[data-hook="acr-average-stars-rating-text"]',
            'div.ipqd2A',
            'div._3LWZlK',
            'div.index-overallRating > div:first-child',
            'div.F7nice span[aria-hidden="true"]'
        ];
        for (const sel of ratingSelectors) {
            const el = document.querySelector(sel);
            if (el) {
                const match = (el.textContent || "").match(/([1-5](?:\.\d)?)/);
                if (match) {
                    displayedRating = parseFloat(match[1]);
                    break;
                }
            }
        }

        const priceSelectors = [
            '.a-price .a-offscreen',
            '#priceblock_ourprice',
            '#priceblock_dealprice',
            'div.Nx9bqj.CxhGGd',
            'div._30jeq3._16Jk6d',
            'span.pdp-price strong',
            '[itemprop="price"]'
        ];
        for (const sel of priceSelectors) {
            const el = document.querySelector(sel);
            if (el) {
                const rawPrice = cleanText(el.textContent || el.getAttribute("content") || "");
                const priceMatch = rawPrice.match(/(?:₹|Rs\.?|\$)\s?[\d,]+(?:\.\d{1,2})?/i);
                if (priceMatch) {
                    currentPrice = priceMatch[0];
                    break;
                }
            }
        }

        const bodySample = (document.body ? document.body.innerText : "").slice(0, 4500);
        const urgencyTimerDetected =
            /(offer ends in|hurry! only \d+ left|deal expires in|flash sale ends)\s*\d{0,2}:?\d{2}/i.test(bodySample);

        return {
            current_price: currentPrice,
            displayed_rating: displayedRating,
            urgency_timer_detected: urgencyTimerDetected,
            product_specs: extractProductSpecs()
        };
    }

    function parseAmazonDoc(doc) {
        const reviews = [];
        const seen = new Set();

        doc.querySelectorAll(
            '[data-hook="review"], [data-hook="global-review"], div[id^="customer_review-"]'
        ).forEach(container => {
            const body =
                container.querySelector('[data-hook="review-body"] span') ||
                container.querySelector('[data-hook="review-body"]') ||
                container.querySelector('[data-hook="reviewText"] span') ||
                container.querySelector('[data-hook="reviewText"]') ||
                container.querySelector('.review-text-content span');

            if (!body) return;
            const clone = body.cloneNode(true);
            clone.querySelectorAll('a, script, style').forEach(el => el.remove());

            const nameEl = container.querySelector('.a-profile-name');
            const profileLink = container.querySelector('a.a-profile[href*="/gp/profile/"]');
            const dateEl = container.querySelector('[data-hook="review-date"]');

            let reviewerId = "";
            if (profileLink) {
                const match = profileLink.getAttribute("href").match(/amzn1\.account\.[A-Z0-9]+/i);
                reviewerId = match ? match[0] : profileLink.getAttribute("href").split("?")[0];
            }

            addUniqueReview(reviews, seen, {
                text: clone.textContent,
                reviewer_name: nameEl ? nameEl.textContent : "Amazon Customer",
                reviewer_id: reviewerId,
                review_date: dateEl ? dateEl.textContent : ""
            }, 10);
        });

        return reviews;
    }

    async function extractAmazonReviews() {
        const domReviews = parseAmazonDoc(document);
        if (domReviews.length >= 5) return domReviews;

        const urlMatch = window.location.pathname.match(
            /\/(?:dp|gp\/product|product-reviews|portal\/customer-reviews)\/([A-Z0-9]{10})/i
        );
        const asinInput = document.querySelector('input#ASIN, input[name="ASIN"]');
        const asin = urlMatch ? urlMatch[1] : (asinInput ? asinInput.value.trim() : null);

        if (asin) {
            const allReviews = [...domReviews];
            const seen = new Set(domReviews.map(r => r.text));

            for (let page = 1; page <= 2; page++) {
                try {
                    const res = await fetch(
                        `${window.location.origin}/product-reviews/${asin}?pageNumber=${page}&sortBy=recent`,
                        { credentials: "include" }
                    );
                    if (!res.ok) break;
                    const html = await res.text();
                    if (html.includes('id="ap_email"') || res.url.includes("/ap/signin")) break;

                    const doc = new DOMParser().parseFromString(html, "text/html");
                    const pageReviews = parseAmazonDoc(doc);
                    if (pageReviews.length === 0) break;

                    pageReviews.forEach(r => addUniqueReview(allReviews, seen, r, 10));
                } catch {
                    break;
                }
            }

            if (allReviews.length > 0) return allReviews;
        }
        return domReviews;
    }

    function extractFlipkartReviews() {
        const reviews = [];
        const seen = new Set();

        document.querySelectorAll('div.col._2wzgFH, div.RcXBOT, div._1AtVbE').forEach(card => {
            const body = card.querySelector('div.t-ZTKy, div._6K-7Co, div.ZmyHeo');
            if (!body) return;
            const clone = body.cloneNode(true);
            clone.querySelectorAll('span._1BWGvX, a').forEach(n => n.remove());
            const nameEl = card.querySelector('p._2sc7ZR._2V5EHH, p._2NsDsF');
            addUniqueReview(reviews, seen, {
                text: clone.textContent,
                reviewer_name: nameEl ? nameEl.textContent : "Flipkart Customer"
            }, 10);
        });

        if (reviews.length === 0) {
            const anchors = Array.from(document.querySelectorAll('div, span, p')).filter(el => {
                const txt = (el.textContent || "").trim();
                return el.children.length <= 2 && /^(Review for:|Certified Buyer|Verified Buyer)/i.test(txt);
            });

            anchors.forEach(anchor => {
                let card = anchor.parentElement;
                for (let i = 0; i < 4 && card && card.parentElement; i++) {
                    if ((card.textContent || "").length > 60 && (card.textContent || "").length < 3000) break;
                    card = card.parentElement;
                }
                if (!card) return;

                const blocks = Array.from(card.querySelectorAll('div, p, span'))
                    .filter(el => el.children.length === 0)
                    .map(el => cleanText(el.textContent))
                    .filter(t =>
                        t.length >= 20 &&
                        !/^(Review for:|Certified Buyer|Verified Buyer|Most Helpful|Latest|Positive|Negative)/i.test(t)
                    );

                if (blocks.length > 0) {
                    const reviewText = blocks.sort((a, b) => b.length - a.length)[0];
                    addUniqueReview(reviews, seen, {
                        text: reviewText,
                        reviewer_name: "Flipkart Customer"
                    }, 15);
                }
            });
        }
        return reviews;
    }

    function extractMyntraReviews() {
        const reviews = [];
        const seen = new Set();

        document.querySelectorAll('.user-review-userReviewWrapper, [class*="userReviewWrapper"], [class*="review-card"]').forEach(card => {
            const body = card.querySelector('.user-review-reviewTextWrapper, [class*="reviewText"], p');
            if (!body) return;
            const clone = body.cloneNode(true);
            clone.querySelectorAll('button, a, script, style').forEach(n => n.remove());
            const nameEl = card.querySelector('.user-review-left span:first-child, [class*="userName"]');
            addUniqueReview(reviews, seen, {
                text: clone.textContent,
                reviewer_name: nameEl ? nameEl.textContent : "Myntra Shopper"
            }, 10);
        });
        return reviews;
    }

    async function extractGoogleMapsReviews() {
        const reviews = [];
        const seen = new Set();
        document.querySelectorAll('div[data-review-id]').forEach(card => {
            const body = card.querySelector('span.wiI7pd, div.MyEned span');
            if (!body) return;
            const nameEl = card.querySelector('div.d4r55, button[data-href*="/contrib/"] div');
            const dateEl = card.querySelector('span.rsqaWe');
            addUniqueReview(reviews, seen, {
                text: body.textContent,
                reviewer_name: nameEl ? nameEl.textContent : "Google Reviewer",
                review_date: dateEl ? dateEl.textContent : ""
            }, 15);
        });
        return reviews;
    }

    function extractGenericDOMReviews() {
        const reviews = [];
        const seen = new Set();
        const selectors = [
            '[data-hook="review-body"]',
            '[data-testid*="review-text"]',
            '[class*="review-text"]',
            '[class*="reviewText"]',
            '[class*="review-body"]'
        ];
        selectors.forEach(selector => {
            document.querySelectorAll(selector).forEach(el => {
                if (el.closest('header, nav, footer')) return;
                addUniqueReview(reviews, seen, { text: el.textContent }, 20);
            });
        });
        return reviews;
    }

    async function runExtraction() {
        const host = window.location.hostname.toLowerCase();
        let reviews = [];
        let source = "Web Store";

        try {
            if (host.includes("amazon.")) {
                reviews = await extractAmazonReviews();
                source = "Amazon India";
            } else if (host.includes("flipkart.")) {
                reviews = extractFlipkartReviews();
                source = "Flipkart";
            } else if (host.includes("myntra.")) {
                reviews = extractMyntraReviews();
                source = "Myntra";
            } else if (host.includes("google.") && window.location.pathname.includes("/maps")) {
                reviews = await extractGoogleMapsReviews();
                source = "Google Maps";
            }
        } catch {}

        if (reviews.length === 0) {
            reviews = extractGenericDOMReviews();
        }

        return {
            reviews: reviews.slice(0, 25),
            source,
            ...extractPageSignals()
        };
    }

    // ========================================================================
    // 3. FLOATING SHADOW-DOM CHATBOT UI
    // ========================================================================

    const hostEl = document.createElement("div");
    hostEl.id = "reviewshield-floating-root";
    document.body.appendChild(hostEl);
    const shadow = hostEl.attachShadow({ mode: "open" });

    shadow.innerHTML = `
        <style>
            * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }

            .launcher {
                position: fixed;
                bottom: 22px;
                right: 22px;
                z-index: 2147483647;
                display: flex;
                align-items: center;
                gap: 10px;
                padding: 11px 16px;
                border-radius: 999px;
                border: 1px solid rgba(139, 124, 255, 0.45);
                background: linear-gradient(135deg, #131b31 0%, #0b1222 100%);
                color: #f8fafc;
                cursor: pointer;
                box-shadow: 0 12px 32px rgba(2, 6, 23, 0.55), 0 0 0 1px rgba(139, 124, 255, 0.2);
                transition: transform 0.2s ease, box-shadow 0.2s ease;
            }
            .launcher:hover {
                transform: translateY(-2px);
                box-shadow: 0 16px 38px rgba(117, 101, 237, 0.45);
            }
            .launcher-icon {
                width: 30px;
                height: 30px;
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                background: linear-gradient(135deg, #7565ed, #38bdf8);
                font-size: 16px;
            }
            .launcher-label {
                font-size: 13px;
                font-weight: 700;
                letter-spacing: -0.01em;
            }
            .launcher-pill {
                font-size: 10px;
                font-weight: 800;
                padding: 3px 8px;
                border-radius: 999px;
                background: rgba(52, 211, 153, 0.16);
                color: #6ee7b7;
                border: 1px solid rgba(52, 211, 153, 0.35);
            }
            .launcher-pill.warn {
                background: rgba(251, 191, 36, 0.16);
                color: #fcd34d;
                border-color: rgba(251, 191, 36, 0.35);
            }
            .launcher-pill.danger {
                background: rgba(244, 63, 94, 0.2);
                color: #fda4af;
                border-color: rgba(244, 63, 94, 0.45);
            }

            .panel {
                position: fixed;
                bottom: 82px;
                right: 22px;
                width: 400px;
                max-width: calc(100vw - 32px);
                height: 575px;
                max-height: calc(100vh - 110px);
                z-index: 2147483647;
                display: none;
                flex-direction: column;
                border-radius: 20px;
                overflow: hidden;
                background: #0b1120;
                border: 1px solid rgba(148, 163, 184, 0.2);
                box-shadow: 0 24px 60px rgba(2, 6, 23, 0.75);
                color: #e2e8f0;
            }
            .panel.open { display: flex; }

            .header {
                padding: 14px 16px;
                background: linear-gradient(120deg, #161f38 0%, #0f172a 100%);
                border-bottom: 1px solid rgba(148, 163, 184, 0.14);
                display: flex;
                align-items: center;
                justify-content: space-between;
            }
            .header-title {
                display: flex;
                align-items: center;
                gap: 8px;
                font-weight: 700;
                font-size: 14px;
                color: #fff;
            }
            .header-actions {
                display: flex;
                align-items: center;
                gap: 6px;
            }
            .icon-btn {
                background: rgba(148, 163, 184, 0.12);
                border: 1px solid rgba(148, 163, 184, 0.2);
                color: #cbd5e1;
                border-radius: 8px;
                padding: 4px 8px;
                font-size: 11px;
                font-weight: 600;
                cursor: pointer;
            }
            .icon-btn:hover { background: rgba(139, 124, 255, 0.25); color: #fff; }

            .tabs {
                display: flex;
                background: #080d19;
                border-bottom: 1px solid rgba(148, 163, 184, 0.12);
            }
            .tab {
                flex: 1;
                padding: 9px 6px;
                text-align: center;
                font-size: 11.5px;
                font-weight: 700;
                color: #94a3b8;
                background: transparent;
                border: none;
                border-bottom: 2px solid transparent;
                cursor: pointer;
            }
            .tab.active {
                color: #a5b4fc;
                border-bottom-color: #8b7cff;
                background: rgba(139, 124, 255, 0.08);
            }

            .body {
                flex: 1;
                overflow-y: auto;
                padding: 14px;
                display: flex;
                flex-direction: column;
                gap: 10px;
            }

            .chat-msg {
                padding: 10px 12px;
                border-radius: 14px;
                font-size: 12.5px;
                line-height: 1.5;
                max-width: 92%;
            }
            .chat-msg.bot {
                align-self: flex-start;
                background: #131d33;
                border: 1px solid rgba(148, 163, 184, 0.15);
                color: #e2e8f0;
            }
            .chat-msg.user {
                align-self: flex-end;
                background: linear-gradient(135deg, #6d5ce8, #4f46e5);
                color: #fff;
            }
            .chat-msg.alert {
                align-self: stretch;
                max-width: 100%;
                background: rgba(244, 63, 94, 0.14);
                border: 1px solid rgba(244, 63, 94, 0.4);
                color: #fecdd3;
            }
            .chat-msg.safe {
                align-self: stretch;
                max-width: 100%;
                background: rgba(16, 185, 129, 0.12);
                border: 1px solid rgba(16, 185, 129, 0.35);
                color: #a7f3d0;
            }

            .quick-chips {
                display: flex;
                flex-wrap: wrap;
                gap: 6px;
                margin-top: 4px;
            }
            .chip {
                font-size: 11px;
                padding: 5px 9px;
                border-radius: 999px;
                background: rgba(139, 124, 255, 0.14);
                border: 1px solid rgba(139, 124, 255, 0.32);
                color: #c7d2fe;
                cursor: pointer;
            }
            .chip:hover { background: rgba(139, 124, 255, 0.3); color: #fff; }

            .store-card {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 9px 11px;
                border-radius: 11px;
                background: #131d33;
                border: 1px solid rgba(148, 163, 184, 0.16);
                text-decoration: none;
                color: #f8fafc;
                font-size: 12px;
            }
            .store-card:hover { border-color: #8b7cff; background: #192642; }
            .store-tag { font-size: 10.5px; color: #38bdf8; font-weight: 600; }

            .review-row {
                padding: 9px 11px;
                border-radius: 11px;
                background: #11192c;
                border: 1px solid rgba(148, 163, 184, 0.12);
                font-size: 12px;
            }
            .review-head {
                display: flex;
                justify-content: space-between;
                margin-bottom: 4px;
                font-weight: 700;
                font-size: 11px;
            }
            .badge-gen { color: #34d399; }
            .badge-dec { color: #fb7185; }

            .chat-footer {
                padding: 10px 12px;
                background: #080d19;
                border-top: 1px solid rgba(148, 163, 184, 0.14);
                display: flex;
                gap: 8px;
            }
            .chat-input {
                flex: 1;
                background: #131d33;
                border: 1px solid rgba(148, 163, 184, 0.22);
                border-radius: 10px;
                padding: 8px 11px;
                color: #f8fafc;
                font-size: 12px;
                outline: none;
            }
            .send-btn {
                background: linear-gradient(135deg, #7565ed, #4f46e5);
                border: none;
                color: #fff;
                border-radius: 10px;
                padding: 0 14px;
                font-size: 12px;
                font-weight: 700;
                cursor: pointer;
            }
        </style>

        <button class="launcher" id="rsLauncher" title="Open PhishLens × ReviewShield Assistant">
            <span class="launcher-icon">🛡️</span>
            <span class="launcher-label">PhishLens × ReviewShield</span>
            <span class="launcher-pill" id="rsPill">Checking...</span>
        </button>

        <div class="panel" id="rsPanel">
            <div class="header">
                <div class="header-title">🛡️ PhishLens × ReviewShield</div>
                <div class="header-actions">
                    <button class="icon-btn" id="rsDeepBtn" title="Open Full PhishLens Audit">🔍 Audit</button>
                    <button class="icon-btn" id="rsRescanBtn">↻ Scan</button>
                    <button class="icon-btn" id="rsCloseBtn">✕</button>
                </div>
            </div>

            <div class="tabs">
                <button class="tab active" data-tab="chat">💬 AI Assistant</button>
                <button class="tab" data-tab="reviews">🧾 Reviews (<span id="rsRevCount">0</span>)</button>
                <button class="tab" data-tab="prices">🛒 Low Prices</button>
            </div>

            <div class="body" id="rsChatView"></div>
            <div class="body" id="rsReviewsView" style="display:none;"></div>
            <div class="body" id="rsPricesView" style="display:none;"></div>

            <div class="chat-footer">
                <input class="chat-input" id="rsChatInput" placeholder="Ask about product features, specs, fake reviews, price..." />
                <button class="send-btn" id="rsSendBtn">Ask</button>
            </div>
        </div>
    `;

    // ========================================================================
    // 4. UI REFERENCES & TAB SWITCHING
    // ========================================================================

    const launcher = shadow.getElementById("rsLauncher");
    const panel = shadow.getElementById("rsPanel");
    const pill = shadow.getElementById("rsPill");
    const chatView = shadow.getElementById("rsChatView");
    const reviewsView = shadow.getElementById("rsReviewsView");
    const pricesView = shadow.getElementById("rsPricesView");
    const chatInput = shadow.getElementById("rsChatInput");
    const revCountEl = shadow.getElementById("rsRevCount");

    launcher.addEventListener("click", () => {
        isPanelOpen = !isPanelOpen;
        panel.classList.toggle("open", isPanelOpen);
        if (isPanelOpen && window.location.href !== lastScannedUrl) {
            scanCurrentPage(true);
        }
    });

    shadow.getElementById("rsCloseBtn").addEventListener("click", () => {
        isPanelOpen = false;
        panel.classList.remove("open");
    });

    shadow.getElementById("rsRescanBtn").addEventListener("click", () => {
        scanCurrentPage(true);
    });

    const deepBtn = shadow.getElementById("rsDeepBtn");
    if (deepBtn) {
        deepBtn.addEventListener("click", () => {
            window.open(`${DASHBOARD_URL}/?scan=${encodeURIComponent(window.location.href)}`, "_blank", "noopener,noreferrer");
        });
    }

    shadow.querySelectorAll(".tab").forEach(tabBtn => {
        tabBtn.addEventListener("click", () => {
            shadow.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
            tabBtn.classList.add("active");
            const target = tabBtn.dataset.tab;
            chatView.style.display = target === "chat" ? "flex" : "none";
            reviewsView.style.display = target === "reviews" ? "flex" : "none";
            pricesView.style.display = target === "prices" ? "flex" : "none";
        });
    });

    function appendChatMessage(htmlText, type = "bot") {
        const div = document.createElement("div");
        div.className = `chat-msg ${type}`;
        div.innerHTML = htmlText;
        chatView.appendChild(div);
        chatView.scrollTop = chatView.scrollHeight;
        return div;
    }

    // ========================================================================
    // 5. FULL PAGE SCAN PIPELINE
    // ========================================================================

    async function scanCurrentPage(force = false) {
        if (isScanning) return;
        const url = window.location.href;
        if (!force && url === lastScannedUrl) return;

        isScanning = true;
        lastScannedUrl = url;
        pill.className = "launcher-pill";
        pill.textContent = "Scanning...";
        chatView.innerHTML = "";
        appendChatMessage("🔍 Reading product specs, checking website safety, and auditing customer reviews...");

        const productName = getCleanProductName();
        const extracted = await runExtraction();
        currentMeta = { productName, ...extracted };

        try {
            if (!extracted.reviews || extracted.reviews.length === 0) {
                currentIntel = await apiPostJson(INTEL_URL, {
                    product_name: productName,
                    product_url: url,
                    current_price: extracted.current_price || "",
                    displayed_rating: extracted.displayed_rating,
                    urgency_timer_detected: extracted.urgency_timer_detected,
                    reviews: []
                });
                renderNoReviewState(currentIntel);
                return;
            }

            const analyzed = [];
            for (let i = 0; i < extracted.reviews.length; i += 5) {
                const chunk = extracted.reviews.slice(i, i + 5);
                const results = await Promise.allSettled(
                    chunk.map(r => apiPostJson(PREDICT_URL, { review: r.text }))
                );

                results.forEach((outcome, idx) => {
                    if (outcome.status === "fulfilled") {
                        const val = outcome.value;
                        analyzed.push({
                            review: chunk[idx].text,
                            reviewer_name: chunk[idx].reviewer_name,
                            reviewer_id: chunk[idx].reviewer_id,
                            review_date: chunk[idx].review_date,
                            prediction: val.prediction,
                            confidence: val.confidence,
                            ai_probability: val.ai_probability || 15,
                            author_type: val.author_type || "Human-Written"
                        });
                    }
                });
            }

            currentReviews = analyzed;
            revCountEl.textContent = analyzed.length;

            const payloadReviews = analyzed.map(r => ({
                review: r.review,
                reviewer_name: r.reviewer_name,
                reviewer_id: r.reviewer_id,
                review_date: r.review_date,
                prediction: r.prediction,
                confidence: r.confidence > 1 ? r.confidence / 100 : r.confidence
            }));

            const [savedData, intelData] = await Promise.all([
                apiPostJson(SAVE_URL, {
                    product_name: productName,
                    product_url: url,
                    reviews: payloadReviews
                }),
                apiPostJson(INTEL_URL, {
                    product_name: productName,
                    product_url: url,
                    current_price: extracted.current_price || "",
                    displayed_rating: extracted.displayed_rating,
                    urgency_timer_detected: extracted.urgency_timer_detected,
                    reviews: payloadReviews
                })
            ]);

            currentSaveData = savedData;
            currentIntel = intelData;

            renderFullScanReport(productName, extracted, analyzed, currentSaveData, currentIntel);
        } catch {
            pill.className = "launcher-pill warn";
            pill.textContent = "API Offline";
            appendChatMessage("⚠️ Cannot reach unified backend (<code>127.0.0.1:8000</code>). Start FastAPI to enable live AI analysis.", "alert");
        } finally {
            isScanning = false;
        }
    }

    function renderNoReviewState(intel) {
        const phishing = intel.phishing || {};
        chatView.innerHTML = "";

        if (phishing.risk_level === "Phishing Risk") {
            pill.className = "launcher-pill danger";
            pill.textContent = "🚨 Fishy Site";
            appendChatMessage(`<strong>${phishing.status}</strong><br>${(phishing.reasons || []).join("<br>• ")}`, "alert");
        } else if (phishing.risk_level === "Caution") {
            pill.className = "launcher-pill warn";
            pill.textContent = "⚠️ Unverified";
            appendChatMessage(`<strong>${phishing.status}</strong><br>${(phishing.reasons || []).join("<br>• ")}`, "alert");
        } else {
            pill.className = "launcher-pill";
            pill.textContent = "✓ Safe Store";
            appendChatMessage(`<strong>${phishing.status || "Verified Store"}</strong><br>Ask me about this product's specs or browse to a product page with reviews for a full trust audit.`, "safe");
        }
        renderStoreLinks(intel.recommendations || []);
    }

    function renderFullScanReport(productName, extracted, analyzed, saveData, intel) {
        const phishing = intel.phishing || {};
        const insights = intel.insights || {};
        const genuineCount = analyzed.filter(r => r.prediction === "Genuine").length;
        const deceptiveCount = analyzed.length - genuineCount;
        const genPct = Math.round((genuineCount / Math.max(analyzed.length, 1)) * 100);

        chatView.innerHTML = "";

        if (phishing.risk_level === "Phishing Risk" || saveData.collusion_detected || genPct < 60) {
            pill.className = "launcher-pill danger";
            pill.textContent = phishing.risk_level === "Phishing Risk" ? "🚨 Fishy Site" : `⚠️ ${genPct}% Trusted`;
        } else if (genPct < 80) {
            pill.className = "launcher-pill warn";
            pill.textContent = `${genPct}% Trusted`;
        } else {
            pill.className = "launcher-pill";
            pill.textContent = `✓ ${genPct}% Trusted`;
        }

        if (phishing.risk_level === "Phishing Risk" || phishing.risk_level === "Caution") {
            appendChatMessage(`<strong>${phishing.status}</strong><br>• ${(phishing.reasons || []).join("<br>• ")}`, "alert");
        } else {
            const priceText = extracted.current_price ? ` · Price: <strong>${extracted.current_price}</strong>` : "";
            appendChatMessage(`🛡️ <strong>${phishing.status || "Verified Store"}</strong>${priceText}`, "safe");
        }

        if (saveData.collusion_detected) {
            appendChatMessage(`🚨 <strong>PR Agency / Collusion Alert:</strong><br>${saveData.collusion_summary}`, "alert");
        }

        const trueRating = insights.adjusted_rating ? ` · Adjusted Rating: <strong>${insights.adjusted_rating}★</strong>` : "";
        appendChatMessage(
            `<strong>${productName.slice(0, 70)}</strong><br>` +
            `Verdict: <strong>${saveData.recommendation}</strong>${trueRating}<br>` +
            `✅ Genuine: <strong>${genuineCount}</strong> (${genPct}%) · 🚩 Flagged: <strong>${deceptiveCount}</strong><br><br>` +
            `<strong>👍 Genuine Pros:</strong> ${(insights.pros || []).join(", ")}<br>` +
            `<strong>👎 Genuine Cons:</strong> ${(insights.cons || []).join(", ")}`
        );

        const chipBox = document.createElement("div");
        chipBox.className = "quick-chips";
        [
            "What are the key features?",
            "Should I buy this?",
            "Any PR agency fake reviews?",
            "Where is the lowest price?"
        ].forEach(q => {
            const btn = document.createElement("button");
            btn.className = "chip";
            btn.textContent = q;
            btn.addEventListener("click", () => handleUserQuestion(q));
            chipBox.appendChild(btn);
        });
        chatView.appendChild(chipBox);

        reviewsView.innerHTML = analyzed.map(r => `
            <div class="review-row">
                <div class="review-head">
                    <span>${r.reviewer_name}${r.author_type === "AI-Prompted" ? " · 🤖 AI" : ""}</span>
                    <span class="${r.prediction === "Genuine" ? "badge-gen" : "badge-dec"}">${r.prediction} (${r.confidence}%)</span>
                </div>
                <div style="color:#cbd5e1;">${r.review.slice(0, 180)}${r.review.length > 180 ? "..." : ""}</div>
            </div>
        `).join("");

        renderStoreLinks(intel.recommendations || []);
    }

    function renderStoreLinks(stores) {
        if (!stores.length) {
            pricesView.innerHTML = `<div class="chat-msg bot">No alternative store links generated yet.</div>`;
            return;
        }
        pricesView.innerHTML =
            `<div class="chat-msg bot">Compare lowest prices across verified Indian storefronts:</div>` +
            stores.map(s => `
                <a class="store-card" href="${s.url}" target="_blank" rel="noopener noreferrer">
                    <div>
                        <div style="font-weight:700;">${s.store}</div>
                        <div class="store-tag">${s.tag}</div>
                    </div>
                    <span>↗</span>
                </a>
            `).join("");
    }

    // ========================================================================
    // 6. API-POWERED PRODUCT & REVIEW CHATBOT
    // ========================================================================

    async function handleUserQuestion(question) {
        const q = question.trim();
        if (!q) return;

        shadow.querySelector('.tab[data-tab="chat"]').click();
        appendChatMessage(q, "user");
        const thinkingBubble = appendChatMessage("⏳ Analyzing product specs & verified buyer reviews...");

        const insights = (currentIntel && currentIntel.insights) || {};
        const phishing = (currentIntel && currentIntel.phishing) || {};

        const payload = {
            question: q,
            product_name: currentMeta.productName || getCleanProductName(),
            product_url: window.location.href,
            current_price: currentMeta.current_price || "",
            product_specs: currentMeta.product_specs || extractProductSpecs(),
            phishing_status: phishing.status || "Checked",
            verdict: (currentSaveData && currentSaveData.recommendation) || "Audited",
            adjusted_rating: insights.adjusted_rating || null,
            pros: insights.pros || [],
            cons: insights.cons || [],
            burst_note: insights.burst_note || "",
            reviews: currentReviews.map(r => ({
                review: r.review,
                reviewer_name: r.reviewer_name,
                reviewer_id: r.reviewer_id,
                review_date: r.review_date,
                prediction: r.prediction,
                confidence: r.confidence > 1 ? r.confidence / 100 : r.confidence
            })),
            store_links: (currentIntel && currentIntel.recommendations) || []
        };

        try {
            const data = await apiPostJson(CHAT_URL, payload);
            thinkingBubble.innerHTML = data.answer || "Could not generate an answer.";
        } catch {
            thinkingBubble.innerHTML = "⚠️ Backend API unreachable. Make sure FastAPI is running on port 8000.";
        }
    }

    shadow.getElementById("rsSendBtn").addEventListener("click", () => {
        handleUserQuestion(chatInput.value);
        chatInput.value = "";
    });

    chatInput.addEventListener("keydown", e => {
        if (e.key === "Enter") {
            handleUserQuestion(chatInput.value);
            chatInput.value = "";
        }
    });

    // ========================================================================
    // 7. AUTO-DETECT NAVIGATION ACROSS E-COMMERCE PAGES
    // ========================================================================

    setTimeout(() => scanCurrentPage(false), 1200);

    let observerTimer = null;
    const urlObserver = new MutationObserver(() => {
        if (window.location.href !== lastScannedUrl) {
            clearTimeout(observerTimer);
            observerTimer = setTimeout(() => scanCurrentPage(false), 1400);
        }
    });
    urlObserver.observe(document.body, { childList: true, subtree: true });
})();