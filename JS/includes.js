// Production fallback for legacy .html URLs when the host serves both versions.
(function redirectLegacyHtmlPath() {
    var host = (window.location.hostname || '').toLowerCase();
    var isProductionHost = host === 'www.knightgroup.com' || host === 'knightgroup.com';

    if (!isProductionHost) {
        return;
    }

    var path = window.location.pathname || '';
    if (!/\.html$/i.test(path)) {
        return;
    }

    var cleanPath = path.replace(/\/index\.html$/i, '/').replace(/\.html$/i, '') || '/';
    var target = cleanPath + window.location.search + window.location.hash;
    var current = path + window.location.search + window.location.hash;

    if (target !== current) {
        window.location.replace(target);
    }
})();

(function kgBootAnalytics() {
    if (window.kgEnsureAnalytics) {
        window.kgEnsureAnalytics();
        return;
    }
    if (document.querySelector('script[src*="kg-analytics."]')) return;
    var script = document.createElement('script');
    script.src = '/JS/kg-analytics.min.js?v=20261226-datalayer';
    script.async = true;
    document.head.appendChild(script);
})();

(function kgEarlyPartialPrefetch() {
    window.__kgPartialCache = window.__kgPartialCache || {};
    var version = '20261005-nav';
    ['/header.html?v=' + version, '/footer.html?v=' + version].forEach(function (path) {
        if (window.__kgPartialCache[path]) return;
        window.__kgPartialCache[path] = fetch(path, { credentials: 'same-origin' })
            .then(function (res) { return res.ok ? res.text() : ''; })
            .catch(function () { return ''; });
    });
})();

// Dynamic HTML includes system
class HTMLInclude {
    constructor() {
        this.ensureCriticalSharedStyles();
        this.ensureHeaderStyles();
        this.ensureKgMotionAssets();
        this.ensureKgNavMegaScript();
        this.loadIncludes();
    }

    ensureHeaderStyles() {
        const headerVersion = '20261226-header-sync';
        const partialVersion = '20261005-nav';
        const desiredHref = '/CSS/header.min.css?v=' + headerVersion;
        const existing = document.getElementById('kg-header-css') || document.querySelector('link[href*="header.min.css"]');
        if (existing) {
            if (existing.getAttribute('href') !== desiredHref) {
                // Never mutate an already-loaded stylesheet href in-place; tearing down
                // header.min.css mid-paint lets injected mega-menu markup render unstyled
                // and spike mobile CLS (e.g. 1.905 on /services). Load in parallel and swap on load.
                if (!document.querySelector(`link[href="${desiredHref}"]`)) {
                    const nextLink = document.createElement('link');
                    nextLink.rel = 'stylesheet';
                    nextLink.href = desiredHref;
                    nextLink.addEventListener('load', () => {
                        if (existing.parentNode && existing !== nextLink) {
                            existing.remove();
                        }
                        nextLink.id = 'kg-header-css';
                    }, { once: true });
                    document.head.appendChild(nextLink);
                }
            }
        } else {
            const link = document.createElement('link');
            link.id = 'kg-header-css';
            link.rel = 'stylesheet';
            link.href = desiredHref;
            document.head.appendChild(link);
        }

        this.prefetchPartial('/header.html?v=' + partialVersion, 'kg-preload-header');
        this.prefetchPartial('/footer.html?v=' + partialVersion, 'kg-preload-footer');
    }

    prefetchPartial(url, marker) {
        if (window.__kgPartialCache && window.__kgPartialCache[url]) return;
        if (document.querySelector(`link[data-${marker}]`)) return;
        const link = document.createElement('link');
        link.rel = 'preload';
        link.as = 'fetch';
        link.href = url;
        link.crossOrigin = 'anonymous';
        link.setAttribute(`data-${marker}`, '');
        document.head.appendChild(link);
    }

    ensureKgMotionAssets() {
        const motionVersion = '20261226-header-sync';

        if (!document.getElementById('kg-redesign-css') && !document.querySelector('link[href*="kg-redesign.min.css"], link[href*="kg-redesign.css"]')) {
            const link = document.createElement('link');
            link.id = 'kg-redesign-css';
            link.rel = 'stylesheet';
            link.href = '/CSS/kg-redesign.min.css?v=' + motionVersion;
            document.head.appendChild(link);
        }
    }

    ensureKgNavMegaScript() {
        const navVersion = '20260701-unified-includes';

        if (!document.getElementById('kg-nav-mega-js') && !document.querySelector('script[src*="kg-nav-mega.js"]')) {
            const script = document.createElement('script');
            script.id = 'kg-nav-mega-js';
            script.src = '/JS/kg-nav-mega.js?v=' + navVersion;
            script.defer = true;
            document.head.appendChild(script);
        }
    }

    ensureCriticalSharedStyles() {
        if (document.getElementById('critical-shared-button-styles')) return;

        const style = document.createElement('style');
        style.id = 'critical-shared-button-styles';
        style.textContent = `
            .btn-primary {
                background: #9a2f2f;
                background-color: #9a2f2f;
                background-image: none;
                color: #fff;
                padding: 10px 24px;
                border: 2px solid #9a2f2f;
                border-radius: 6px;
                font-weight: 600;
                text-decoration: none;
                transition: background 0.2s;
                font-size: 1rem;
                display: inline-block;
            }

            .btn-primary:hover {
                background: #6f2024;
                background-color: #6f2024;
                border-color: #6f2024;
            }

            .btn-secondary {
                background: #fff;
                background-color: #fff;
                background-image: none;
                color: #9a2f2f;
                border: 2px solid #9a2f2f;
                padding: 10px 24px;
                border-radius: 6px;
                font-weight: 600;
                text-decoration: none;
                transition: background 0.2s, color 0.2s;
                font-size: 1rem;
                display: inline-block;
            }

            .btn-secondary:hover {
                background: #9a2f2f;
                color: #fff;
            }

            button.btn-primary,
            button.btn-secondary {
                -webkit-appearance: none;
                appearance: none;
                cursor: pointer;
                font-family: inherit;
            }
        `;

        document.head.appendChild(style);
    }

    // Security: only allow same-origin relative paths (no http:// or // URLs)
    _isSafePartialPath(path) {
        return !/^(https?:)?\/\//i.test(path);
    }

    // Sanitize a DOM element tree before injecting:
    // - Removes script, iframe, object, embed, template elements
    // - Strips javascript: and data: (non-image) URLs from href/src/action
    // Note: on* event handlers are intentionally kept — header/footer are same-origin
    // static files controlled by this repo; removing onclick breaks toggleMobileMenu().
    _sanitizeElement(root) {
        const BLOCKED_TAGS = ['script', 'iframe', 'object', 'embed', 'template'];
        BLOCKED_TAGS.forEach(tag => {
            root.querySelectorAll(tag).forEach(el => el.remove());
        });
        const UNSAFE_URL_ATTRS = ['href', 'src', 'action', 'formaction'];
        root.querySelectorAll('*').forEach(el => {
            // Strip javascript: and data: (non-image) URLs only
            UNSAFE_URL_ATTRS.forEach(attrName => {
                const val = el.getAttribute(attrName);
                if (val && /^\s*(javascript:|data:(?!image\/))/i.test(val)) {
                    el.removeAttribute(attrName);
                }
            });
        });
    }

    // Fetch a partial, hoist its <link> and <style> tags to document.head,
    // sanitize the remaining content, then inject into targetElement.
    async _fetchPartialText(path) {
        if (!this._isSafePartialPath(path)) return '';

        const cache = window.__kgPartialCache;
        if (cache && cache[path]) {
            return cache[path];
        }

        const res = await fetch(path);
        if (!res.ok) return '';
        const text = await res.text();
        if (cache) cache[path] = Promise.resolve(text);
        return text;
    }

    async _fetchAndInject(targetElement, path, pathPrefix) {
        if (!this._isSafePartialPath(path)) return;
        try {
            const text = await this._fetchPartialText(path);
            if (!text) return;

            // Parse safely — DOMParser puts <link>/<style> found before body content into <head>
            const parser = new DOMParser();
            const doc = parser.parseFromString(text, 'text/html');

            // Hoist <link> tags (preconnect, preload, stylesheet) — deduplicated by href
            doc.querySelectorAll('link').forEach(link => {
                const href = link.getAttribute('href') || '';
                const existing = document.head.querySelector(`link[href="${href.replace(/"/g, '\\"')}"]`);
                if (!existing) {
                    document.head.appendChild(link.cloneNode(true));
                }
            });

            // Hoist <style> blocks — DOMParser puts them in <head> for fragment files,
            // so they would be lost if we only inject doc.body.innerHTML.
            // Use a data attribute to avoid re-hoisting on repeated loads.
            doc.querySelectorAll('style').forEach(style => {
                const id = style.textContent.trim().slice(0, 40); // fingerprint
                const alreadyHoisted = Array.from(document.head.querySelectorAll('style'))
                    .some(s => s.textContent.trim().slice(0, 40) === id);
                if (!alreadyHoisted) {
                    document.head.appendChild(style.cloneNode(true));
                }
            });

            // Remove hoisted elements so they don't duplicate in body fragment
            doc.querySelectorAll('link, style').forEach(el => el.remove());

            // Sanitize body fragment before injection
            this._sanitizeElement(doc.body);

            // Freeze element height during swap to prevent CLS.
            // When innerHTML is replaced, the element briefly collapses to 0px
            // before new content renders, causing sticky header to shift page content.
            const prevHeight = targetElement.offsetHeight;
            if (prevHeight > 0) targetElement.style.minHeight = prevHeight + 'px';

            // Inject remaining content
            targetElement.innerHTML = doc.body.innerHTML;

            // Clear the freeze — real content now defines the height
            if (prevHeight > 0) targetElement.style.minHeight = '';

            this.fixRelativePaths(targetElement);
        } catch (error) {
            console.error('Error loading partial:', path, error);
        }
    }

    moveCrawlHubBeforeFooter() {
        const crawlHub = document.querySelector('.kg-crawl-hub');
        const footerElement = document.getElementById('footer-include');

        if (!crawlHub || !footerElement || !footerElement.parentNode) {
            return;
        }

        // Homepage closing stack (and other in-page placements) control crawl hub order.
        if (crawlHub.closest('#kg-closing-stack, .kg-closing-stack, main, #main-content')) {
            return;
        }

        if (crawlHub.nextElementSibling === footerElement) {
            return;
        }

        footerElement.parentNode.insertBefore(crawlHub, footerElement);
    }

    async loadIncludes() {
        // Run-once guard — prevent double execution if constructor is called more than once
        if (window._knightGroupIncludesLoaded) return;
        window._knightGroupIncludesLoaded = true;

        const includeVersion = '20261005-nav';

        const headerElement = document.getElementById('header-include');
        const footerElement = document.getElementById('footer-include');
        const includeTasks = [];

        if (headerElement) {
            includeTasks.push(this._fetchAndInject(headerElement, '/header.html?v=' + includeVersion, ''));
        }

        if (footerElement) {
            this.moveCrawlHubBeforeFooter();
            includeTasks.push(this._fetchAndInject(footerElement, '/footer.html?v=' + includeVersion, ''));
        }

        if (includeTasks.length) {
            await Promise.all(includeTasks);
        }

        this.moveCrawlHubBeforeFooter();
        this.initializeAfterIncludes();
        this.setActiveNavItem();
        if (typeof window.kgInitEnterAnimations === 'function') {
            window.kgInitEnterAnimations();
        }
        if (typeof window.kgInitNavMegaMenus === 'function') {
            window.kgInitNavMegaMenus();
        }
        if (typeof window.kgFitHeaderNav === 'function') {
            window.requestAnimationFrame(function () {
                window.kgFitHeaderNav();
                window.requestAnimationFrame(window.kgFitHeaderNav);
            });
        }
        if (typeof window.kgInitLeadTracking === 'function') {
            window.kgInitLeadTracking();
        }
        document.dispatchEvent(new CustomEvent('kg-includes-ready'));
    }

    initializeAfterIncludes() {
        if (this._kgAfterIncludesInit) return;
        this._kgAfterIncludesInit = true;

        // ── Mobile menu toggle ────────────────────────────────────────────────
        window.toggleMobileMenu = function(forceClose) {
            const menu     = document.getElementById('mobileMenu');
            const backdrop = document.getElementById('mobileBackdrop');
            const toggle   = document.getElementById('mobileMenuToggle');
            if (!menu) return;
            const isOpen = menu.classList.contains('active');
            if (forceClose || isOpen) {
                menu.classList.remove('active');
                if (backdrop) backdrop.classList.remove('active');
                menu.setAttribute('aria-hidden', 'true');
                menu.hidden = true;
                menu.inert = true;
                if (backdrop) {
                    backdrop.hidden = true;
                    backdrop.setAttribute('aria-hidden', 'true');
                }
                if (toggle) toggle.setAttribute('aria-expanded', 'false');
                if (typeof window.resetKgMobileSubmenus === 'function') {
                    window.resetKgMobileSubmenus();
                }
                document.body.style.overflow = '';
            } else {
                menu.hidden = false;
                menu.inert = false;
                menu.setAttribute('aria-hidden', 'false');
                if (backdrop) {
                    backdrop.hidden = false;
                    backdrop.setAttribute('aria-hidden', 'false');
                }
                menu.classList.add('active');
                if (backdrop) backdrop.classList.add('active');
                if (toggle) toggle.setAttribute('aria-expanded', 'true');
                document.body.style.overflow = 'hidden';
            }
        };

        // ── Close menu on backdrop click ──────────────────────────────────────
        const backdrop = document.getElementById('mobileBackdrop');
        if (backdrop) {
            backdrop.addEventListener('click', () => window.toggleMobileMenu(true));
        }

        const mobileMenuToggle = document.getElementById('mobileMenuToggle');
        if (mobileMenuToggle) {
            mobileMenuToggle.addEventListener('click', () => window.toggleMobileMenu());
        }

        const mobileMenuClose = document.getElementById('mobileMenuClose');
        if (mobileMenuClose) {
            mobileMenuClose.addEventListener('click', () => window.toggleMobileMenu(true));
        }

        const mobileMenu = document.getElementById('mobileMenu');
        if (mobileMenu) {
            mobileMenu.hidden = true;
            mobileMenu.inert = true;
            mobileMenu.setAttribute('aria-hidden', 'true');
        }
        if (backdrop) {
            backdrop.hidden = true;
            backdrop.setAttribute('aria-hidden', 'true');
        }

        // ── Close menu when a nav link is tapped ─────────────────────────────
        document.querySelectorAll('.mobile-menu a').forEach(link => {
            link.addEventListener('click', () => window.toggleMobileMenu(true));
        });

        // ── Close on Escape key ───────────────────────────────────────────────
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') window.toggleMobileMenu(true);
        });

        // ── Close when resized to desktop ─────────────────────────────────────
        window.addEventListener('resize', () => {
            if (window.innerWidth > 1200) window.toggleMobileMenu(true);
        });

        // ── Email picker modal ────────────────────────────────────────────────
        const TO      = 'nknight@knightgroup.com';
        const SUBJECT = encodeURIComponent('Knight Group Inquiry');
        const BODY    = encodeURIComponent('Hi, I found your website and would like to inquire about your services.');

        document.querySelectorAll('a[href^="mailto:nknight@knightgroup.com"]').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const m = document.getElementById('emailPickerModal');
                if (m) m.style.display = 'flex';
            });
        });

        function setHref(id, url) { const el = document.getElementById(id); if (el) el.href = url; }
        setHref('emailOptGmail',   'https://mail.google.com/mail/?view=cm&to=' + TO + '&su=' + SUBJECT + '&body=' + BODY);
        setHref('emailOptOutlook', 'https://outlook.live.com/mail/0/deeplink/compose?to=' + TO + '&subject=' + SUBJECT + '&body=' + BODY);
        setHref('emailOptYahoo',   'https://compose.mail.yahoo.com/?to=' + TO + '&subject=' + SUBJECT + '&body=' + BODY);
        setHref('emailOptDefault', 'mailto:' + TO + '?subject=' + SUBJECT + '&body=' + BODY);

        window.closeEmailModal = function() {
            const modal = document.getElementById('emailPickerModal');
            if (modal) modal.style.display = 'none';
        };

        const closeBtn = document.getElementById('emailPickerClose');
        const modal    = document.getElementById('emailPickerModal');
        if (closeBtn) closeBtn.addEventListener('click', window.closeEmailModal);
        if (modal)    modal.addEventListener('click', (e) => { if (e.target === modal) window.closeEmailModal(); });
    }

    setActiveNavItem() {
        const currentPath = window.location.pathname;
        const currentSlug = currentPath.replace(/\.html$/, '').replace(/^\//, '') || 'index';

        // Collect which links to activate (all reads first, then batch writes)
        const toActivate = [];
        const navLinks = document.querySelectorAll('nav a');
        navLinks.forEach(link => {
            const href = link.getAttribute('href');
            if (!href) return;
            const hrefSlug = href.replace(/\.html$/, '').replace(/^\/+/, '') || 'index';
            if (hrefSlug === currentSlug) {
                toActivate.push(link);
            }
            if (currentPath.includes('/Services/')) {
                const currentFile = currentSlug.split('/').pop();
                const hrefFile = hrefSlug.split('/').pop();
                if (hrefFile && hrefFile === currentFile) {
                    toActivate.push(link);
                }
            }
        });

        if (currentPath.includes('/Services/')) {
            const servicesLink = document.querySelector('nav a[href="services.html"], nav a[href="../services.html"], nav a[href="/services"], nav a[href="/services.html"]');
            if (servicesLink && servicesLink.textContent.trim() === 'Services') {
                toActivate.push(servicesLink);
            }
        }

        // Batch all writes via classList — avoids forced reflow from inline style churn
        toActivate.forEach(link => link.classList.add('nav-active'));
    }

    toRootSitePath(path) {
        if (!path || /^(?:https?:)?\/\//i.test(path) || /^(?:mailto:|tel:|sms:|smsto:|#)/i.test(path)) {
            return path;
        }
        if (path.startsWith('/')) {
            return path;
        }
        const normalized = path.replace(/^(\.\.\/)+/, '');
        return '/' + normalized;
    }

    toRootAssetPath(path) {
        if (!path || /^(?:https?:)?\/\//i.test(path) || path.startsWith('data:')) {
            return path;
        }
        if (path.startsWith('/')) {
            return path;
        }
        const normalized = path.replace(/^(\.\.\/)+/, '');
        if (/^(Images|GalleryImages|CSS|JS)\//.test(normalized)) {
            const parts = normalized.split('?');
            return '/' + parts[0] + (parts.length > 1 ? '?' + parts.slice(1).join('?') : '');
        }
        return path;
    }

    fixRelativePaths(element) {
        const images = element.querySelectorAll('img');
        images.forEach(img => {
            const src = img.getAttribute('src');
            if (src) {
                const rootAsset = this.toRootAssetPath(src);
                if (rootAsset !== src) {
                    img.setAttribute('src', rootAsset);
                }
            }
        });

        const sources = element.querySelectorAll('source');
        sources.forEach(source => {
            const srcset = source.getAttribute('srcset');
            if (srcset) {
                const pieces = srcset.split(',').map(part => {
                    const tokens = part.trim().split(/\s+/);
                    if (!tokens.length) return part;
                    tokens[0] = this.toRootAssetPath(tokens[0]);
                    return tokens.join(' ');
                });
                const rootSrcset = pieces.join(', ');
                if (rootSrcset !== srcset) {
                    source.setAttribute('srcset', rootSrcset);
                }
            }
        });

        const links = element.querySelectorAll('a');
        links.forEach(link => {
            const href = link.getAttribute('href');
            if (!href) return;
            if (/^\/+(?:sms:|smsto:|tel:|mailto:)/i.test(href)) {
                link.setAttribute('href', href.replace(/^\/+/, ''));
                return;
            }
            const rootHref = this.toRootSitePath(href);
            if (rootHref !== href) {
                link.setAttribute('href', rootHref);
            }
        });
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new HTMLInclude();
});

// Form submission handler with email fallback (for pages that have forms)
function handleFormSubmit(event) {
    // If Formspree is not set up (YOUR_FORM_ID still placeholder), use mailto fallback
    if (event.target.action.includes('YOUR_FORM_ID')) {
        event.preventDefault();
        
        // Collect form data
        const formData = new FormData(event.target);
        const data = Object.fromEntries(formData.entries());
        
        // Create email content
        const subject = `Service Request from ${data.name}`;
        const body = `
Name: ${data.name}
Phone: ${data.phone}
Email: ${data.email}
Service: ${data.service}
Timeline: ${data.timeline}
Address: ${data.address}

Project Description:
${data.message}
        `.trim();
        
        // Create mailto link
    const mailtoLink = `mailto:nknight@knightgroup.com?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
        
        // Open default email client
        window.location.href = mailtoLink;
        
        // Show success message
        alert('Opening your email client to send the request. If it doesn\'t work, please call us at (813) 649-3341');
        
        return false;
    }
    
    // If Formspree is properly configured, allow normal submission
    return true;
}

(function kgLeadTracking() {
    const STORAGE_KEY = 'kg:lastLeadSubmit';
    const TRACKED_ATTR = 'data-kg-lead-tracked';
    const ATTR_KEY = 'kg:firstTouch';

    function pageType() {
        const path = (window.location.pathname || '/').replace(/\.html$/i, '');
        if (path === '/' || path === '/index') return 'home';
        if (path.indexOf('home-watch') !== -1 || path.indexOf('snowbird') !== -1) return 'home_watch';
        if (path.indexOf('property-manager') !== -1 || path.indexOf('rental-turnover') !== -1) return 'property_manager';
        if (path.startsWith('/Services/')) return 'service';
        if (path.startsWith('/gallery/')) return 'gallery';
        if (/handyman$/.test(path)) return 'location';
        if (path.includes('pricing')) return 'pricing';
        if (path.includes('booking')) return 'booking';
        if (path.includes('contact')) return 'contact';
        return 'content';
    }

    function inferFormType(form) {
        var request = fieldValue(form, 'request_type').toLowerCase();
        var path = ((window.location.pathname || '') + ' ' + fieldValue(form, 'service_page')).toLowerCase();
        if (request.indexOf('home watch') !== -1 || path.indexOf('home-watch') !== -1 || path.indexOf('snowbird') !== -1) {
            return 'home_watch';
        }
        if (request.indexOf('property manager') !== -1 || path.indexOf('property-manager') !== -1 || path.indexOf('rental-turnover') !== -1) {
            return 'property_manager';
        }
        if (request.indexOf('contractor') !== -1 || path.indexOf('/join') !== -1) {
            return 'contractor_application';
        }
        return 'homeowner';
    }

    function fieldValue(form, name) {
        const field = form ? form.querySelector(`[name="${name}"]`) : null;
        return field ? (field.value || '').trim() : '';
    }

    function ensureHidden(form, name, value) {
        if (!form || form.querySelector(`[name="${name}"]`)) return;
        const input = document.createElement('input');
        input.type = 'hidden';
        input.name = name;
        input.value = value || '';
        form.appendChild(input);
    }

    function firstTouch() {
        if (typeof window.kgAttribution === 'function') return window.kgAttribution();
        try {
            return JSON.parse(window.sessionStorage.getItem(ATTR_KEY) || '{}');
        } catch (error) {
            return {};
        }
    }

    function pushLeadEvent(eventName, details) {
        if (typeof window.kgAnalyticsTrack === 'function') {
            window.kgAnalyticsTrack(eventName, details);
            return;
        }
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push(Object.assign({
            event: eventName,
            page_path: window.location.pathname || '/',
            page_title: document.title || '',
            page_type: pageType()
        }, firstTouch(), details || {}));
    }

    function formDetails(form) {
        return {
            form_id: form.id || '',
            form_class: form.className || '',
            form_type: inferFormType(form),
            service_page: fieldValue(form, 'service_page'),
            request_type: fieldValue(form, 'request_type'),
            selected_service: fieldValue(form, 'service'),
            heard_from: fieldValue(form, 'heard_from'),
            city_or_area: fieldValue(form, 'area') || fieldValue(form, 'city')
        };
    }

    function createLeadEventId(prefix) {
        if (typeof window.kgCreateEventId === 'function') {
            return window.kgCreateEventId(prefix || 'lead');
        }
        var tag = String(prefix || 'lead').toLowerCase().replace(/[^a-z0-9_]/g, '').slice(0, 24) || 'lead';
        try {
            if (window.crypto && typeof window.crypto.randomUUID === 'function') {
                return 'kg_' + tag + '_' + window.crypto.randomUUID().replace(/-/g, '').slice(0, 16);
            }
        } catch (error) {}
        return 'kg_' + tag + '_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 10);
    }

    // Keep hidden POST fields strictly limited to Dispatch formspree_leads.py _FIELD_NAMES;
    // extended paid-click IDs (gclid/fbclid/wbraid/gbraid), fbp/fbc, and event_id flow via
    // dataLayer/gtag/sessionStorage until Dispatch _FIELD_NAMES explicitly whitelists them.
    function addAttributionFields(form) {
        const touch = firstTouch();
        const params = new URLSearchParams(window.location.search);
        ensureHidden(form, 'landing_page', touch.landing_page || window.location.pathname || '/');
        ensureHidden(form, 'page_title', document.title || '');
        ensureHidden(form, 'referrer', touch.referrer || document.referrer || '');
        ensureHidden(form, 'utm_source', params.get('utm_source') || touch.utm_source || '');
        ensureHidden(form, 'utm_medium', params.get('utm_medium') || touch.utm_medium || '');
        ensureHidden(form, 'utm_campaign', params.get('utm_campaign') || touch.utm_campaign || '');
        ensureHidden(form, 'utm_content', params.get('utm_content') || touch.utm_content || '');
        ensureHidden(form, 'form_type', inferFormType(form));
    }

    var PHOTO_ERROR = 'Add photos here, or check that you will text them to (813) 649-3341.';
    var MAX_PHOTO_BYTES = 8 * 1024 * 1024;

    function estimatePhotoInputs(form) {
        return {
            file: form.querySelector('input[type="file"][name="photos"]'),
            box: form.querySelector('input[type="checkbox"][name="text_photos"]'),
            error: form.querySelector('.kg-photo-error')
        };
    }

    function formHasPhotoGate(form) {
        var bits = estimatePhotoInputs(form);
        return !!(bits.file || bits.box);
    }

    function formRequiresPhotos(form) {
        if (!form || !formHasPhotoGate(form)) return false;
        if ((form.getAttribute('data-kg-photos') || '').toLowerCase() === 'optional') return false;
        return true;
    }

    function showPhotoError(form, show, message) {
        var bits = estimatePhotoInputs(form);
        if (!bits.error) return;
        bits.error.hidden = !show;
        if (message) bits.error.textContent = message;
        if (show) bits.error.setAttribute('role', 'alert');
        else bits.error.removeAttribute('role');
    }

    function kgPrepareEstimatePhotos(form) {
        if (!form || !formHasPhotoGate(form)) return true;
        var bits = estimatePhotoInputs(form);
        var hasFiles = !!(bits.file && bits.file.files && bits.file.files.length > 0);
        var willText = !!(bits.box && bits.box.checked);
        var required = formRequiresPhotos(form);
        var i;
        if (required && !hasFiles && !willText) {
            showPhotoError(form, true, PHOTO_ERROR);
            pushLeadEvent('form_error', Object.assign(formDetails(form), { error_reason: 'photo_required' }));
            if (bits.file) {
                try { bits.file.focus(); } catch (err) {}
            } else if (bits.box) {
                try { bits.box.focus(); } catch (err) {}
            }
            return false;
        }
        if (hasFiles) {
            for (i = 0; i < bits.file.files.length; i += 1) {
                if (bits.file.files[i].size > MAX_PHOTO_BYTES) {
                    showPhotoError(form, true, 'Each photo needs to be under 8 MB, or text them to (813) 649-3341 instead.');
                    pushLeadEvent('form_error', Object.assign(formDetails(form), { error_reason: 'photo_too_large' }));
                    return false;
                }
            }
            form.setAttribute('enctype', 'multipart/form-data');
        } else {
            form.removeAttribute('enctype');
        }
        showPhotoError(form, false);
        return true;
    }

    var DOCS_ERROR = 'Check that you will email W-9, liability insurance, and workers\' comp (or exemption) to nknight@knightgroup.com.';
    var DOCS_UPLOAD_ERROR = 'This form cannot accept file uploads, so the attachments were cleared. Email the PDFs to nknight@knightgroup.com, check the box, and submit again.';
    var MAX_DOC_BYTES = 8 * 1024 * 1024;
    var CONTRACTOR_FILE_NAMES = ['w9', 'insurance_coi', 'workers_comp'];

    function contractorDocInputs(form) {
        return {
            files: CONTRACTOR_FILE_NAMES.map(function (name) {
                return form.querySelector('input[type="file"][name="' + name + '"]');
            }),
            box: form.querySelector('input[type="checkbox"][name="email_docs"]'),
            error: form.querySelector('.kg-docs-error')
        };
    }

    function formHasDocsGate(form) {
        var bits = contractorDocInputs(form);
        var hasFile = bits.files.some(function (input) { return !!input; });
        return !!(hasFile || bits.box);
    }

    function fileChosen(input) {
        return !!(input && input.files && input.files.length > 0);
    }

    function showDocsError(form, show, message) {
        var bits = contractorDocInputs(form);
        if (!bits.error) return;
        bits.error.hidden = !show;
        if (message) bits.error.textContent = message;
        if (show) bits.error.setAttribute('role', 'alert');
        else bits.error.removeAttribute('role');
    }

    function kgPrepareContractorDocs(form) {
        if (!form || !formHasDocsGate(form)) return true;
        var bits = contractorDocInputs(form);
        var requiredInputs = bits.files.filter(Boolean);
        var allFiles = requiredInputs.length > 0 && requiredInputs.every(fileChosen);
        var willEmail = !!(bits.box && bits.box.checked);
        var i, j, input;
        if (!allFiles && !willEmail) {
            showDocsError(form, true, DOCS_ERROR);
            pushLeadEvent('form_error', Object.assign(formDetails(form), { error_reason: 'docs_required' }));
            for (i = 0; i < bits.files.length; i += 1) {
                if (bits.files[i] && !fileChosen(bits.files[i])) {
                    try { bits.files[i].focus(); } catch (err) {}
                    break;
                }
            }
            return false;
        }
        for (i = 0; i < bits.files.length; i += 1) {
            input = bits.files[i];
            if (!input || !input.files) continue;
            for (j = 0; j < input.files.length; j += 1) {
                if (input.files[j].size > MAX_DOC_BYTES) {
                    showDocsError(form, true, 'Each file needs to be under 8 MB, or email the PDFs to nknight@knightgroup.com instead.');
                    pushLeadEvent('form_error', Object.assign(formDetails(form), { error_reason: 'docs_too_large' }));
                    return false;
                }
            }
        }
        if (bits.files.some(fileChosen)) {
            var action = form.getAttribute('action') || '';
            if (action.indexOf('formspree.io') !== -1 || action.indexOf('kg-contact-turnstile') !== -1) {
                bits.files.forEach(function (fileInput) {
                    if (fileInput) fileInput.value = '';
                });
                form.removeAttribute('enctype');
                showDocsError(form, true, DOCS_UPLOAD_ERROR);
                pushLeadEvent('form_error', Object.assign(formDetails(form), { error_reason: 'docs_upload_unsupported' }));
                return false;
            }
            form.setAttribute('enctype', 'multipart/form-data');
        }
        showDocsError(form, false);
        return true;
    }

    function kgPrepareFormGates(form) {
        return kgPrepareEstimatePhotos(form) && kgPrepareContractorDocs(form);
    }

    window.kgPrepareEstimatePhotos = kgPrepareFormGates;
    window.kgPrepareContractorDocs = kgPrepareContractorDocs;

    function bindForm(form) {
        if (!form || form.getAttribute(TRACKED_ATTR) === '1') return;
        form.setAttribute(TRACKED_ATTR, '1');
        const phone = form.elements.namedItem('phone');
        const description = form.elements.namedItem('message') || form.elements.namedItem('description');
        if (phone) {
            phone.required = true;
            phone.minLength = Math.max(phone.minLength || 0, 10);
        }
        if (description && !description.closest('.kg-field--optional')) {
            description.required = true;
            description.minLength = Math.max(description.minLength || 0, 5);
        }
        addAttributionFields(form);

        form.addEventListener('focusin', function () {
            if (form.dataset.kgStarted === '1') return;
            form.dataset.kgStarted = '1';
            pushLeadEvent('form_start', formDetails(form));
        });

        if (formHasPhotoGate(form)) {
            var photoBits = estimatePhotoInputs(form);
            function clearPhotoErrorIfReady() {
                var bits = estimatePhotoInputs(form);
                var hasFiles = !!(bits.file && bits.file.files && bits.file.files.length > 0);
                var willText = !!(bits.box && bits.box.checked);
                if (hasFiles || willText) showPhotoError(form, false);
            }
            if (photoBits.file) photoBits.file.addEventListener('change', clearPhotoErrorIfReady);
            if (photoBits.box) photoBits.box.addEventListener('change', clearPhotoErrorIfReady);
        }

        if (formHasDocsGate(form)) {
            var docBits = contractorDocInputs(form);
            function clearDocsErrorIfReady() {
                var bits = contractorDocInputs(form);
                var requiredInputs = bits.files.filter(Boolean);
                var allFiles = requiredInputs.length > 0 && requiredInputs.every(fileChosen);
                var willEmail = !!(bits.box && bits.box.checked);
                if (allFiles || willEmail) showDocsError(form, false);
            }
            docBits.files.forEach(function (input) {
                if (input) input.addEventListener('change', clearDocsErrorIfReady);
            });
            if (docBits.box) docBits.box.addEventListener('change', clearDocsErrorIfReady);
        }

        form.addEventListener('submit', function (e) {
            if (!kgPrepareFormGates(form)) {
                e.preventDefault();
                e.stopImmediatePropagation();
                return;
            }
        }, true);
    }

    // Emit form_submit (and downstream generate_lead) in document bubble phase
    // strictly after kg-form-guard.js and all form-level checks have allowed the submit,
    // so blocked honeypot/Turnstile/bot-spam/minWait retries never inflate GA4 form_submit.
    document.addEventListener('submit', function (e) {
        const form = e.target;
        if (!form || !form.getAttribute || form.getAttribute(TRACKED_ATTR) !== '1') return;
        if (e.defaultPrevented || form.dataset.kgSubmitBlocked === '1') return;
        const details = formDetails(form);
        const eventId = createLeadEventId('lead');
        details.event_id = eventId;
        details.lead_event_id = eventId;
        details.destination = form.getAttribute('action') || '';
        try {
            window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(Object.assign({
                submitted_at: new Date().toISOString(),
                source_path: window.location.pathname || '/'
            }, details)));
        } catch (error) {
            // Ignore storage failures; analytics events still fire.
        }
        pushLeadEvent('form_submit', details);
    }, false);

    function ctaLocation(link) {
        if (!link || !link.closest) return 'body';
        if (link.closest('#emailPickerModal')) return 'modal';
        if (link.closest('.mobile-menu')) return 'mobile_menu';
        if (link.closest('header')) return 'header';
        if (link.closest('.kg-intent-strip, .kg-sticky, .mobile-sticky, .floating-cta, .sticky-cta')) return 'sticky_bar';
        if (link.closest('.kg-hero, .hero, .hero-section, #heroEstimateForm')) return 'hero';
        if (link.closest('aside, .sidebar, .service-sidebar')) return 'sidebar';
        if (link.closest('footer')) return 'footer';
        return 'body';
    }

    function bindPhoneLinks(root) {
        (root || document).querySelectorAll('a[href^="tel:"]').forEach(function (link) {
            if (link.dataset.kgPhoneTracked === '1') return;
            link.dataset.kgPhoneTracked = '1';
            link.addEventListener('click', function () {
                pushLeadEvent('phone_click', {
                    phone_href: link.getAttribute('href') || '',
                    cta_text: (link.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 120),
                    cta_location: ctaLocation(link),
                    form_type: inferFormType(null)
                });
            });
        });
    }

    function bindSmsLinks(root) {
        (root || document).querySelectorAll('a[href^="sms:"]').forEach(function (link) {
            if (link.dataset.kgSmsTracked === '1') return;
            link.dataset.kgSmsTracked = '1';
            link.addEventListener('click', function () {
                pushLeadEvent('sms_click', {
                    sms_href: link.getAttribute('href') || '',
                    cta_text: (link.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 120),
                    cta_location: ctaLocation(link),
                    form_type: inferFormType(null)
                });
            });
        });
    }

    function bindEmailLinks(root) {
        (root || document).querySelectorAll('a[href^="mailto:"]').forEach(function (link) {
            if (link.id === 'emailOptDefault' || link.closest('#emailPickerModal')) return;
            if (link.dataset.kgEmailTracked === '1') return;
            link.dataset.kgEmailTracked = '1';
            link.addEventListener('click', function () {
                pushLeadEvent('email_click', {
                    email_client: document.getElementById('emailPickerModal') ? 'modal_open' : 'default',
                    cta_text: (link.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 120),
                    cta_location: ctaLocation(link)
                });
            });
        });
        var modalMap = {
            emailOptGmail: 'gmail',
            emailOptOutlook: 'outlook',
            emailOptYahoo: 'yahoo',
            emailOptDefault: 'default'
        };
        Object.keys(modalMap).forEach(function (id) {
            var opt = document.getElementById(id);
            if (!opt || opt.dataset.kgEmailOptTracked === '1') return;
            opt.dataset.kgEmailOptTracked = '1';
            opt.addEventListener('click', function () {
                pushLeadEvent('email_client_select', {
                    email_client: modalMap[id],
                    cta_text: (opt.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 120),
                    cta_location: 'modal'
                });
            });
        });
    }

    function ctaDestination(link) {
        var rawHref = (link && link.getAttribute('href')) || '';
        if (!rawHref || /^(?:tel:|sms:|smsto:|mailto:|javascript:)/i.test(rawHref)) return '';
        var explicit = link.getAttribute('data-kg-cta');
        if (explicit) return explicit.trim().slice(0, 60);
        if (rawHref.charAt(0) === '#') {
            if (/sidebar-heading|estimate|quote|contact-form|heroestimateform|booking/i.test(rawHref)) {
                return 'estimate_form_anchor';
            }
            return '';
        }
        try {
            var parsed = new URL(rawHref, window.location.origin);
            var host = (parsed.hostname || '').toLowerCase();
            if ((host.indexOf('google.com') !== -1 && parsed.search.indexOf('cid=11011723676705284668') !== -1) || host === 'g.page') {
                return 'google_reviews';
            }
            if (host && host !== (window.location.hostname || '').toLowerCase()) {
                return '';
            }
            var path = parsed.pathname.replace(/\.html$/i, '').replace(/\/$/, '') || '/';
            if (path === '/booking') return 'booking';
            if (path === '/contact') return 'contact';
            if (path === '/pricing') return 'pricing';
            if (link.matches && link.matches('.btn-primary, .kg-cta, .kg-intent-link, .hero-cta, .kg-intent-strip a, .kg-quick-pill')) {
                return path.replace(/^\//, '').replace(/[^a-z0-9/_-]/gi, '').slice(0, 60) || 'home';
            }
        } catch (error) {
            return '';
        }
        return '';
    }

    function bindCtaLinks(root) {
        (root || document).querySelectorAll('a[href]').forEach(function (link) {
            if (link.closest('#emailPickerModal')) return;
            var dest = ctaDestination(link);
            if (!dest || link.dataset.kgCtaTracked === '1') return;
            link.dataset.kgCtaTracked = '1';
            link.addEventListener('click', function () {
                pushLeadEvent('cta_click', {
                    cta_destination: dest,
                    cta_href: (link.getAttribute('href') || '').slice(0, 160),
                    cta_text: (link.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 120),
                    cta_location: ctaLocation(link)
                });
            });
        });
    }

    window.kgTrackLeadEvent = pushLeadEvent;

    window.kgInitLeadTracking = function () {
        document.querySelectorAll('form[action*="formspree.io"], form[action*="kg-contact-turnstile"], form[data-kg-guard], .kg-contact-form, .kg-hero-consultation-form').forEach(bindForm);
        bindPhoneLinks(document);
        bindSmsLinks(document);
        bindEmailLinks(document);
        bindCtaLinks(document);
    };

    document.addEventListener('DOMContentLoaded', window.kgInitLeadTracking);
    document.addEventListener('kg-includes-ready', window.kgInitLeadTracking);
})();

/* KG spam guard (2026-10-22; hardened 2026-12-18 against bot URL/SEO spam; 2026-12-21 autofill protection + custom honeypot->_gotcha mirroring): honeypot (_gotcha/address_2/company_website), 3s minimum fill time, injection & bot-spam pattern block on name/message fields, and 3 submits per 10 min per browser (localStorage). Runs in document capture phase before other submit handlers. */
(function(){var t0=Date.now(),MIN=3000,KEY='kg_form_submits',MAX=3,WIN=600000,HP_CUSTOM=['address_2','company_website'];var BAD=[/\(\s*['"]\s*['"]/,/<\s*script/i,/'\s+or\s+/i,/union\s+(all\s+)?select/i];var SPAM_URL=/https?:\/\/|(?:^|\s)(?:t\.me|wa\.me|bit\.ly|tinyurl\.com)\//i;var SPAM_PITCH=/\b(?:seo\s+services?|backlinks?|guest\s+post|link\s+building|domain\s+authority|crypto|bitcoin|forex|telegram|whatsapp\s+(?:me|us|group)|marketing\s+agency|rank\s+#?1\s+on\s+google)\b/i;function mirrorGotcha(f,val){var clean=String(val||'').trim();if(!f||!clean)return;var g=f.querySelector('[name="_gotcha"]');if(!g){g=document.createElement('input');g.type='text';g.name='_gotcha';g.className='kg-hp';g.tabIndex=-1;g.setAttribute('autocomplete','new-password');g.setAttribute('aria-hidden','true');g.setAttribute('data-lpignore','true');g.setAttribute('data-1p-ignore','true');g.style.cssText='display:none !important';f.appendChild(g);}if(!g.value)g.value=clean;}function hardenHoneypots(root){(root||document).querySelectorAll('form[action*="formspree.io"], form[action*="kg-contact-turnstile"], form[data-kg-guard]').forEach(function(f){f.querySelectorAll('[name="address_2"],[name="company_website"],[name="_gotcha"]').forEach(function(el){el.setAttribute('autocomplete','new-password');el.setAttribute('data-lpignore','true');el.setAttribute('data-1p-ignore','true');var nm=(el.name||'').toLowerCase();if(HP_CUSTOM.indexOf(nm)!==-1&&el.dataset.kgHpMirror!=='1'){el.dataset.kgHpMirror='1';var sync=function(){if(el.value&&el.value.trim())mirrorGotcha(f,el.value);};el.addEventListener('input',sync);el.addEventListener('change',sync);}});});}if(document.readyState!=='loading'){hardenHoneypots(document);}document.addEventListener('DOMContentLoaded',function(){hardenHoneypots(document);});document.addEventListener('kg-includes-ready',function(){hardenHoneypots(document);});function stop(e,f){if(f&&f.dataset)f.dataset.kgSubmitBlocked='1';e.preventDefault();e.stopImmediatePropagation();}function note(f,msg){var n=f.querySelector('.kg-guard-note');if(!n){n=document.createElement('p');n.className='kg-guard-note';n.setAttribute('role','alert');n.style.cssText='color:#b00020;margin:.5em 0 0;font-size:.95em';f.appendChild(n);}n.textContent=msg;}function hits(){try{var a=JSON.parse(localStorage.getItem(KEY)||'[]'),now=Date.now();return a.filter(function(t){return typeof t==='number'&&now-t<WIN;});}catch(x){return [];}}function bad(f){var els=f.querySelectorAll('input[type="text"],input:not([type]),textarea');for(var i=0;i<els.length;i++){var el=els[i],nm=(el.name||'').toLowerCase();if(nm.charAt(0)==='_'||HP_CUSTOM.indexOf(nm)!==-1)continue;if(el.tagName!=='TEXTAREA'&&!/name|message|detail|description|note|comment|project/.test(nm))continue;var v=el.value||'';for(var j=0;j<BAD.length;j++){if(BAD[j].test(v))return 'code';}if(SPAM_URL.test(v)||SPAM_PITCH.test(v))return 'spam';}return '';}document.addEventListener('submit',function(e){var f=e.target;if(!f||!f.getAttribute)return;var act=f.getAttribute('action')||'';if(act.indexOf('formspree.io')===-1&&act.indexOf('kg-contact-turnstile')===-1&&!f.hasAttribute('data-kg-guard'))return;for(var c=0;c<HP_CUSTOM.length;c++){var hpCustom=f.querySelector('[name="'+HP_CUSTOM[c]+'"]');if(hpCustom&&hpCustom.value&&hpCustom.value.trim()){mirrorGotcha(f,hpCustom.value);stop(e,f);return;}}var hp=f.querySelector('[name="_gotcha"]');if(hp&&hp.value&&hp.value.trim()){stop(e,f);return;}var badKind=bad(f);if(badKind==='code'){stop(e,f);note(f,'Please remove special code-like characters from your name or message and try again.');if(typeof window.kgTrackLeadEvent==='function'){window.kgTrackLeadEvent('form_error',{form_id:f.id||'',error_reason:'code_injection'});}return;}if(badKind==='spam'){stop(e,f);note(f,'Links and promotional pitches are blocked. For a real project, call or text photos to (813) 649-3341.');if(typeof window.kgTrackLeadEvent==='function'){window.kgTrackLeadEvent('form_error',{form_id:f.id||'',error_reason:'spam_content'});}return;}var wait=MIN-(Date.now()-t0);if(wait>0&&f.dataset.kgTimed!=='1'){stop(e,f);f.dataset.kgTimed='1';setTimeout(function(){if(f.requestSubmit){f.requestSubmit();}else{f.submit();}},wait);return;}var h=hits();if(h.length>=MAX){stop(e,f);note(f,'You have sent several requests in a few minutes. Please wait a bit, or call us at (813) 649-3341.');if(typeof window.kgTrackLeadEvent==='function'){window.kgTrackLeadEvent('form_error',{form_id:f.id||'',error_reason:'rate_limit'});}return;}if(f.dataset)f.dataset.kgSubmitBlocked='0';h.push(Date.now());try{localStorage.setItem(KEY,JSON.stringify(h));}catch(x){}},true);})();