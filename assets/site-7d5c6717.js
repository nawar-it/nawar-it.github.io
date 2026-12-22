/* Nawar IT Solutions - static site behaviour.
   The pages are pre-rendered HTML; this file adds the interactive parts: the mobile menu,
   the service category filters, the layered hero, the supplier comparison, the managed plan
   anchors and the request form. Nothing here needs a framework. */
(function () {
    'use strict';

    var site = window.NAWAR_SITE || { email: '', whatsappDigits: '' };

    var NAWAR_REQUEST_URL = 'https://nawar-account.nwarictpro.workers.dev/request';
    var siteArabic = (document.documentElement.getAttribute('lang') || 'en').toLowerCase().indexOf('ar') === 0;

    /* ---------- category filters ---------- */

    Array.prototype.forEach.call(document.querySelectorAll('.site-filters'), function (group) {
        var scope = group.parentNode;
        var grid = scope.querySelector('.site-grid');
        var counter = scope.querySelector('.site-result-count');
        var search = scope.querySelector('[data-svc-search]');
        var chips = Array.prototype.slice.call(group.querySelectorAll('.site-chip'));
        var cards = grid ? Array.prototype.slice.call(grid.querySelectorAll('.site-service-card')) : [];
        var total = cards.length;
        var category = 'all';
        var label = '';
        var inLabel = counter && counter.getAttribute('data-in-label') ? counter.getAttribute('data-in-label') : ' in ';
        var arabic = counter && counter.getAttribute('data-digits') === 'ar';

        function toArabic(value) {
            return arabic ? String(value).replace(/[0-9]/g, function (d) { return '\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669'.charAt(+d); }) : String(value);
        }

        function apply() {
            var query = search ? String(search.value || '').trim().toLowerCase() : '';
            var shown = 0;
            cards.forEach(function (card) {
                var okCategory = category === 'all' || card.getAttribute('data-category') === category;
                var okQuery = !query || (card.textContent || '').toLowerCase().indexOf(query) !== -1;
                if (okCategory && okQuery) {
                    card.removeAttribute('hidden');
                    shown += 1;
                } else {
                    card.setAttribute('hidden', '');
                }
            });
            if (counter) {
                var template = counter.getAttribute('data-template') || 'Showing {shown} of {total} services';
                var text = template
                    .replace('{shown}', toArabic(shown))
                    .replace('{total}', toArabic(total));
                if (category !== 'all' && label) text += inLabel + label;
                if (query) text += inLabel + (search.value || '').trim();
                counter.textContent = text;
            }
        }

        chips.forEach(function (chip) {
            chip.addEventListener('click', function () {
                category = chip.getAttribute('data-category') || 'all';
                label = chip.getAttribute('data-label') || '';
                chips.forEach(function (other) {
                    var active = other === chip;
                    other.classList.toggle('is-active', active);
                    other.setAttribute('aria-pressed', active ? 'true' : 'false');
                });
                apply();
            });
        });

        if (search) {
            search.addEventListener('input', apply);
            search.addEventListener('search', apply);
        }
        apply();
    });


    /* ---------- plan comparison tables ---------- */

    Array.prototype.forEach.call(document.querySelectorAll('table[data-compare]'), function (table) {
        var body = table.tBodies[0];
        if (!body) return;
        var rows = Array.prototype.slice.call(body.rows);
        var heads = Array.prototype.slice.call(table.querySelectorAll('thead th[data-sort]'));
        var search = document.querySelector('[data-compare-search]');
        var current = { key: 'usd', dir: 1 };

        function value(row, key) {
            var raw = row.getAttribute('data-' + key);
            var num = parseFloat(raw);
            return isFinite(num) ? num : 0;
        }

        function apply() {
            var query = search ? String(search.value || '').trim().toLowerCase() : '';
            rows.forEach(function (row) {
                var text = (row.textContent || '').toLowerCase();
                row.hidden = query ? text.indexOf(query) === -1 : false;
            });
            rows.sort(function (a, b) { return (value(a, current.key) - value(b, current.key)) * current.dir; });
            rows.forEach(function (row) { body.appendChild(row); });
            heads.forEach(function (th) {
                var active = th.getAttribute('data-sort') === current.key;
                th.setAttribute('aria-sort', active ? (current.dir === 1 ? 'ascending' : 'descending') : 'none');
            });
        }

        heads.forEach(function (th) {
            th.addEventListener('click', function () {
                var key = th.getAttribute('data-sort');
                if (current.key === key) current.dir = -current.dir;
                else { current.key = key; current.dir = 1; }
                apply();
            });
        });

        if (search) {
            search.addEventListener('input', apply);
            search.addEventListener('search', apply);
        }
        apply();
    });

    /* ---------- request form ---------- */

    var section = document.getElementById('request');
    if (!section) return;

    var initialMarkup = section.innerHTML;
    var lastValues = null;
    var t = siteArabic ? {
        errName: 'اكتب الاسم الكامل.',
        errEmail: 'اكتب بريد إلكتروني صحيح.',
        errService: 'اختر الخدمة المطلوبة.',
        errDetails: 'اكتب سطرين عن السيرفر أو المشروع.',
        heading: 'طلبك جاهز للإرسال',
        intro: 'الصفحة لا ترسل الرسائل بنفسها. استخدم واتساب أو البريد أدناه ويصل الطلب كاملًا كما كتبته.',
        wa: 'إرسال على واتساب',
        mail: 'إرسال بالبريد',
        edit: 'تعديل الطلب',
        service: 'الخدمة',
        name: 'الاسم',
        email: 'البريد الإلكتروني',
        company: 'الشركة',
        method: 'طريقة التواصل المفضلة',
        details: 'تفاصيل المشروع',
        missing: 'غير مذكور',
        subject: 'طلب خدمة: '
    } : {
        errName: 'Enter your name.',
        errEmail: 'Enter a valid email address.',
        errService: 'Choose the service you need.',
        errDetails: 'Add a few lines about the server or project.',
        heading: 'Your request is ready to send',
        intro: 'This page cannot send messages by itself. Use WhatsApp or email below and the whole request arrives as written.',
        wa: 'Send on WhatsApp',
        mail: 'Send by email',
        edit: 'Edit request',
        service: 'Service',
        name: 'Name',
        email: 'Email',
        company: 'Company',
        method: 'Preferred contact',
        details: 'Project details',
        missing: 'Not provided',
        subject: 'Service request: '
    };
    var contactButtons = Array.prototype.slice.call(section.querySelectorAll('.site-choice'));

    contactButtons.forEach(function (button) {
        button.addEventListener('click', function () {
            contactButtons.forEach(function (other) {
                var active = other === button;
                other.classList.toggle('is-active', active);
                other.setAttribute('aria-pressed', active ? 'true' : 'false');
            });
        });
    });

    function escapeHtml(value) {
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    function field(name) {
        return section.querySelector('[name="' + name + '"]');
    }

    function clearError(input) {
        if (!input) return;
        input.removeAttribute('aria-invalid');
        var next = input.parentNode.querySelector('.site-error');
        if (next) next.parentNode.removeChild(next);
    }

    function showError(input, message) {
        if (!input) return;
        input.setAttribute('aria-invalid', 'true');
        var existing = input.parentNode.querySelector('.site-error');
        if (existing) existing.parentNode.removeChild(existing);
        var span = document.createElement('span');
        span.className = 'site-error';
        span.textContent = message;
        input.parentNode.appendChild(span);
    }

    Array.prototype.forEach.call(section.querySelectorAll('.site-input'), function (input) {
        input.addEventListener('input', function () {
            clearError(input);
        });
        input.addEventListener('change', function () {
            clearError(input);
        });
    });

    function serviceLabel() {
        var select = field('service');
        if (!select) return '';
        if (select.tagName === 'SELECT') {
            var option = select.options[select.selectedIndex];
            return option && select.value ? option.textContent.trim() : '';
        }
        return select.value.trim();
    }

    function activeMethod() {
        var active = section.querySelector('.site-choice.is-active');
        return active ? active.textContent.trim() : '';
    }

    function buildMessage(values) {
        return t.service + ': ' + values.service + '\n' +
            t.name + ': ' + values.name + '\n' +
            t.email + ': ' + values.email + '\n' +
            t.company + ': ' + (values.company || t.missing) + '\n' +
            t.method + ': ' + values.method + '\n\n' +
            t.details + ':\n' + values.details;
    }

    function submit() {
        var nameInput = field('name');
        var emailInput = field('email');
        var companyInput = field('company');
        var serviceInput = field('service');
        var detailsInput = field('details');

        var values = {
            name: nameInput ? nameInput.value.trim() : '',
            email: emailInput ? emailInput.value.trim() : '',
            company: companyInput ? companyInput.value.trim() : '',
            service: serviceLabel(),
            details: detailsInput ? detailsInput.value.trim() : '',
            method: activeMethod()
        };

        var ok = true;
        if (!values.name) {
            showError(nameInput, t.errName);
            ok = false;
        }
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) {
            showError(emailInput, t.errEmail);
            ok = false;
        }
        if (!values.service) {
            showError(serviceInput, t.errService);
            ok = false;
        }
        if (values.details.length < 10) {
            showError(detailsInput, t.errDetails);
            ok = false;
        }
        if (!ok) return;

        var message = buildMessage(values);
        lastValues = values;
        var subject = t.subject + values.service.split(' — ')[0];
        var rows = [
            [t.service, values.service],
            [t.name, values.name],
            [t.email, values.email]
        ];
        if (values.company) rows.push([t.company, values.company]);
        rows.push([t.method, values.method]);
        rows.push([t.details, values.details]);

        var summary = rows.map(function (row) {
            var valueClass = row[0] === t.details ? ' class="site-summary-details"' : '';
            return '<div><dt>' + escapeHtml(row[0]) + '</dt><dd' + valueClass + '>' +
                escapeHtml(row[1]) + '</dd></div>';
        }).join('');

        section.innerHTML =
            '<h2 class="site-h3" id="site-request-sent">' + escapeHtml(t.heading) + '</h2>' +
            '<p class="site-form-intro">' + escapeHtml(t.intro) + '</p>' +
            '<dl class="site-summary">' + summary + '</dl>' +
            '<div class="site-form-actions">' +
            '<a class="site-btn site-btn-primary" href="' + NAWAR_REQUEST_URL +
                '?item=' + encodeURIComponent(values.service.split(' \u2014 ')[0]) + '">Open this request on the site</a>' +
            '<a class="site-btn site-btn-accent" target="_blank" rel="noreferrer" href="https://wa.me/' +
            encodeURIComponent(site.whatsappDigits) + '?text=' + encodeURIComponent(message) + '">' + escapeHtml(t.wa) + '</a>' +
            '<a class="site-btn site-btn-primary" href="mailto:' + encodeURIComponent(site.email) +
            '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(message) + '">' + escapeHtml(t.mail) + '</a>' +
            '<button type="button" class="site-btn site-btn-ghost" data-edit-request>' + escapeHtml(t.edit) + '</button>' +
            '</div>';

        var edit = section.querySelector('[data-edit-request]');
        if (edit) {
            edit.addEventListener('click', function () {
                section.innerHTML = initialMarkup;
                bindForm();
                restore(lastValues);
            });
        }
    }

    /* Edit request used to hand back an empty form, because the markup it restored was the
       markup the page shipped with. It now puts the visitor's answers back. */
    function restore(values) {
        if (!values) return;
        ['name', 'email', 'company', 'details'].forEach(function (name) {
            var input = field(name);
            if (input) input.value = values[name] || '';
        });
        var select = field('service');
        if (select) {
            if (select.tagName === 'SELECT') {
                for (var i = 0; i < select.options.length; i += 1) {
                    if (select.options[i].textContent.trim() === values.service) {
                        select.selectedIndex = i;
                        break;
                    }
                }
            } else {
                select.value = values.service || '';
            }
        }
        if (values.method) {
            Array.prototype.forEach.call(section.querySelectorAll('.site-choice'), function (button) {
                var active = button.textContent.trim() === values.method;
                button.classList.toggle('is-active', active);
                button.setAttribute('aria-pressed', active ? 'true' : 'false');
            });
        }
    }

    function bindForm() {
        contactButtons = Array.prototype.slice.call(section.querySelectorAll('.site-choice'));
        contactButtons.forEach(function (button) {
            button.addEventListener('click', function () {
                contactButtons.forEach(function (other) {
                    var active = other === button;
                    other.classList.toggle('is-active', active);
                    other.setAttribute('aria-pressed', active ? 'true' : 'false');
                });
            });
        });
        Array.prototype.forEach.call(section.querySelectorAll('.site-input'), function (input) {
            input.addEventListener('input', function () {
                clearError(input);
            });
            input.addEventListener('change', function () {
                clearError(input);
            });
        });
        var send = section.querySelector('[data-send-request]');
        if (send) send.addEventListener('click', submit);
    }

    var sendButton = section.querySelector('[data-send-request]');
    if (sendButton) sendButton.addEventListener('click', submit);


})();

/* ---------- home hero slider ---------- */
(function () {
    'use strict';

    var reduce = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;

    Array.prototype.forEach.call(document.querySelectorAll('.site-hero-slider'), function (root) {
        var slides = Array.prototype.slice.call(root.querySelectorAll('.site-hero-slide'));
        if (slides.length < 2) return;

        var dots = Array.prototype.slice.call(root.querySelectorAll('[data-hero-dot]'));
        var prev = root.querySelector('[data-hero-prev]');
        var next = root.querySelector('[data-hero-next]');
        var rtl = !!root.closest('[dir="rtl"]');
        var index = 0;
        var timer = null;
        var hovering = false;

        function show(value) {
            index = ((value % slides.length) + slides.length) % slides.length;
            slides.forEach(function (slide, i) {
                var active = i === index;
                slide.classList.toggle('is-active', active);
                if (active) {
                    slide.removeAttribute('aria-hidden');
                } else {
                    slide.setAttribute('aria-hidden', 'true');
                }
            });
            dots.forEach(function (dot, i) {
                dot.classList.toggle('is-active', i === index);
                if (i === index) {
                    dot.setAttribute('aria-current', 'true');
                } else {
                    dot.removeAttribute('aria-current');
                }
            });
        }

        function stop() {
            if (timer) {
                window.clearInterval(timer);
                timer = null;
            }
        }

        var paused = false;

        function start() {
            stop();
            if (paused) return;
            if (reduce && reduce.matches) return;
            timer = window.setInterval(function () {
                if (document.visibilityState === 'hidden') return;
                show(index + 1);
            }, 6000);
        }

        if (prev) prev.addEventListener('click', function () { show(index - 1); });
        if (next) next.addEventListener('click', function () { show(index + 1); });
        dots.forEach(function (dot) {
            dot.addEventListener('click', function () {
                show(parseInt(dot.getAttribute('data-hero-dot'), 10) || 0);
            });
        });

        var pauseBtn = root.querySelector('[data-hero-pause]');
        if (pauseBtn) {
            pauseBtn.addEventListener('click', function () {
                paused = !paused;
                pauseBtn.classList.toggle('is-paused', paused);
                pauseBtn.setAttribute('aria-pressed', paused ? 'true' : 'false');
                pauseBtn.setAttribute('aria-label', paused ? pauseBtn.getAttribute('data-label-play') : pauseBtn.getAttribute('data-label-pause'));
                if (paused) { stop(); } else { start(); }
            });
        }

        root.addEventListener('mouseenter', function () { hovering = true; stop(); });
        root.addEventListener('mouseleave', function () { hovering = false; start(); });
        root.addEventListener('focusin', stop);
        root.addEventListener('focusout', function () { if (!hovering) start(); });
        root.addEventListener('keydown', function (event) {
            if (event.key === 'ArrowRight') show(rtl ? index - 1 : index + 1);
            if (event.key === 'ArrowLeft') show(rtl ? index + 1 : index - 1);
        });

        show(0);
        start();
    });

})();

/* ---------- layered hero and supplier comparison ----------
   Their own block: the form code above returns early on pages without a request form. */
(function () {
    'use strict';

    /* ---------- layered hero: rotation, progress, manual navigation ---------- */

    Array.prototype.forEach.call(document.querySelectorAll('.site-lhero'), function (hero) {
        var slides = Array.prototype.slice.call(hero.querySelectorAll('.site-lhero-slide'));
        var bars = Array.prototype.slice.call(hero.querySelectorAll('.site-lhero-bar'));
        var arrows = Array.prototype.slice.call(hero.querySelectorAll('.site-lhero-arrow'));
        if (slides.length < 2) return;

        var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
        var duration = 7000;
        var index = 0;
        var paused = false;
        var timer = null;

        function render() {
            slides.forEach(function (slide, i) {
                var active = i === index;
                slide.classList.toggle('is-active', active);
                if (active) slide.removeAttribute('aria-hidden');
                else slide.setAttribute('aria-hidden', 'true');
                Array.prototype.forEach.call(slide.querySelectorAll('a'), function (link) {
                    if (active) link.removeAttribute('tabindex');
                    else link.setAttribute('tabindex', '-1');
                });
            });
            bars.forEach(function (bar, i) {
                var active = i === index;
                bar.classList.toggle('is-active', active);
                if (active) bar.setAttribute('aria-current', 'true');
                else bar.removeAttribute('aria-current');
                var fill = bar.querySelector('.site-lhero-bar-fill');
                if (fill) {
                    fill.style.animation = 'none';
                    void fill.offsetWidth;
                    fill.style.animation = '';
                }
            });
            hero.setAttribute('data-slide', (slides[index].querySelector('.site-lhero-title') || {}).textContent || String(index));
        }

        function stop() {
            if (timer) window.clearTimeout(timer);
            timer = null;
        }

        function schedule() {
            stop();
            if (paused || (reduce && reduce.matches) || document.visibilityState === 'hidden') return;
            timer = window.setTimeout(function () {
                go(index + 1);
            }, duration);
        }

        function go(next) {
            index = ((next % slides.length) + slides.length) % slides.length;
            render();
            schedule();
        }

        function setPaused(value) {
            paused = value;
            hero.classList.toggle('is-paused', paused);
            if (paused) stop();
            else schedule();
        }

        bars.forEach(function (bar, i) {
            bar.addEventListener('click', function () {
                go(i);
            });
        });
        if (arrows.length >= 2) {
            arrows[0].addEventListener('click', function () {
                go(index - 1);
            });
            arrows[1].addEventListener('click', function () {
                go(index + 1);
            });
        }
        hero.addEventListener('mouseenter', function () {
            setPaused(true);
        });
        hero.addEventListener('mouseleave', function () {
            setPaused(false);
        });
        hero.addEventListener('focusin', function () {
            setPaused(true);
        });
        hero.addEventListener('focusout', function () {
            setPaused(false);
        });
        hero.addEventListener('keydown', function (event) {
            var rtl = document.documentElement.getAttribute('dir') === 'rtl';
            if (event.key === 'ArrowRight') {
                event.preventDefault();
                go(rtl ? index - 1 : index + 1);
            } else if (event.key === 'ArrowLeft') {
                event.preventDefault();
                go(rtl ? index + 1 : index - 1);
            }
        });

        render();
        schedule();
    });

    /* ---------- supplier comparison: filters, counts, detail panels ---------- */

    Array.prototype.forEach.call(document.querySelectorAll('.site-sup'), function (root) {
        var category = root.querySelector('[data-sup-select="category"]');
        var brand = root.querySelector('[data-sup-select="brand"]');
        var toggles = Array.prototype.slice.call(root.querySelectorAll('[data-sup-toggle]'));
        var reset = root.querySelector('[data-sup-reset]');
        var counter = root.querySelector('[data-sup-count]');
        var empty = root.querySelector('[data-sup-empty]');
        var tableRows = Array.prototype.slice.call(root.querySelectorAll('tr[data-category]'));
        var cards = Array.prototype.slice.call(root.querySelectorAll('.site-sup-card'));
        var records = tableRows.concat(cards);
        if (!records.length) return;
        /* the table and the card list carry the same records, so the count follows one of them */
        var total = tableRows.length || cards.length;

        function on(id) {
            var found = root.querySelector('[data-sup-toggle="' + id + '"]');
            return !!(found && found.classList.contains('is-on'));
        }

        function apply() {
            var wantedCategory = category ? category.value : '';
            var wantedBrand = brand ? brand.value : '';
            var activeToggles = toggles.filter(function (toggle) {
                return toggle.classList.contains('is-on');
            });
            var shown = 0;

            records.forEach(function (record) {
                var categories = (record.getAttribute('data-category') || '').split('|');
                var brands = (record.getAttribute('data-brands') || '').split('|');
                var verified = ' ' + (record.getAttribute('data-verified') || '') + ' ';
                var match = true;
                if (wantedCategory && categories.indexOf(wantedCategory) === -1) match = false;
                if (wantedBrand && brands.indexOf(wantedBrand) === -1) match = false;
                activeToggles.forEach(function (toggle) {
                    var id = toggle.getAttribute('data-sup-toggle');
                    if (verified.indexOf(' ' + id + ' ') === -1) match = false;
                });
                if (match) {
                    record.removeAttribute('hidden');
                } else {
                    record.setAttribute('hidden', '');
                    var detail = record.nextElementSibling;
                    if (detail && detail.hasAttribute('data-detail')) detail.setAttribute('hidden', '');
                    var cardDetail = record.querySelector('[data-detail]');
                    if (cardDetail) cardDetail.setAttribute('hidden', '');
                }
            });

            shown = (tableRows.length ? tableRows : cards).filter(function (record) {
                return !record.hasAttribute('hidden');
            }).length;

            if (counter) {
                var template = counter.getAttribute('data-template') || 'Showing {shown} of {total} records';
                var text = template.replace('{shown}', String(shown)).replace('{total}', String(total));
                var note = counter.querySelector('.site-sup-count-note');
                var first = counter.firstChild;
                if (first && first.nodeType === 3) first.nodeValue = text;
                else counter.insertBefore(document.createTextNode(text), counter.firstChild);
                if (note) {
                    var active = (wantedCategory ? 1 : 0) + (wantedBrand ? 1 : 0) + activeToggles.length;
                    note.textContent = active ? (document.documentElement.getAttribute('lang') === 'ar' ? active + ' عوامل تصفية مفعّلة' : active + ' filters on') : '';
                    note.hidden = !active;
                }
            }
            if (empty) {
                if (shown) empty.setAttribute('hidden', '');
                else empty.removeAttribute('hidden');
            }
            if (reset) {
                var any = !!(wantedCategory || wantedBrand || activeToggles.length);
                if (any) reset.removeAttribute('hidden');
                else reset.setAttribute('hidden', '');
            }
        }

        toggles.forEach(function (toggle) {
            toggle.addEventListener('click', function () {
                var active = !toggle.classList.contains('is-on');
                toggle.classList.toggle('is-on', active);
                toggle.setAttribute('aria-pressed', active ? 'true' : 'false');
                apply();
            });
        });
        if (category) category.addEventListener('change', apply);
        if (brand) brand.addEventListener('change', apply);
        if (reset) {
            reset.addEventListener('click', function () {
                if (category) category.value = '';
                if (brand) brand.value = '';
                toggles.forEach(function (toggle) {
                    toggle.classList.remove('is-on');
                    toggle.setAttribute('aria-pressed', 'false');
                });
                apply();
            });
        }

        /* Detail panels: the row and the card each keep theirs in the page, hidden until asked. */
        Array.prototype.forEach.call(root.querySelectorAll('[aria-expanded]'), function (button) {
            button.addEventListener('click', function () {
                var expanded = button.getAttribute('aria-expanded') === 'true';
                button.setAttribute('aria-expanded', expanded ? 'false' : 'true');
                var scope = button.closest('tr') || button.closest('.site-sup-card');
                if (!scope) return;
                var panel = scope.querySelector('[data-detail]') || scope.nextElementSibling;
                if (panel && panel.hasAttribute('data-detail')) {
                    if (expanded) panel.setAttribute('hidden', '');
                    else panel.removeAttribute('hidden');
                }
            });
        });

        apply();
    });


    /* ---------- licence catalogue: search and filters ---------- */

    Array.prototype.forEach.call(document.querySelectorAll('.site-store'), function (root) {
        var search = root.querySelector('[data-store-search]');
        var brand = root.querySelector('[data-store-brand]');
        var chips = Array.prototype.slice.call(root.querySelectorAll('[data-store-chip]'));
        var cards = Array.prototype.slice.call(root.querySelectorAll('[data-store-card]'));
        var counter = root.querySelector('[data-store-count]');
        var empty = root.querySelector('[data-store-empty]');
        if (!cards.length) return;
        var activeChip = 'all';

        function apply() {
            var query = search ? String(search.value || '').trim().toLowerCase() : '';
            var brandValue = brand ? brand.value : '';
            var shown = 0;
            cards.forEach(function (card) {
                var haystack = card.getAttribute('data-name') || '';
                var match = true;
                if (activeChip !== 'all' && card.getAttribute('data-category') !== activeChip) match = false;
                if (brandValue && card.getAttribute('data-brand') !== brandValue) match = false;
                if (query && haystack.indexOf(query) === -1) match = false;
                if (match) {
                    card.removeAttribute('hidden');
                    shown += 1;
                } else {
                    card.setAttribute('hidden', '');
                }
            });
            if (counter) {
                var template = counter.getAttribute('data-template') || 'Showing {shown} of {total} products';
                var totalProducts = counter.getAttribute('data-store-total') || String(cards.length);
                counter.textContent = template
                    .replace('{shown}', String(shown))
                    .replace('{total}', String(totalProducts));
            }
            if (empty) {
                if (shown) empty.setAttribute('hidden', '');
                else empty.removeAttribute('hidden');
            }
        }

        chips.forEach(function (chip) {
            chip.addEventListener('click', function () {
                activeChip = chip.getAttribute('data-store-chip') || 'all';
                chips.forEach(function (other) {
                    var on = other === chip;
                    other.classList.toggle('is-active', on);
                    other.setAttribute('aria-pressed', on ? 'true' : 'false');
                });
                apply();
            });
        });
        if (search) {
            search.addEventListener('input', apply);
            search.addEventListener('search', apply);
        }
        if (brand) brand.addEventListener('change', apply);
        apply();
    });

    /* ---------- mobile menu ---------- */

    Array.prototype.forEach.call(document.querySelectorAll('[data-site-menu-toggle]'), function (button) {
        var panel = document.getElementById(button.getAttribute('aria-controls') || 'site-menu');
        if (!panel) return;

        function setOpen(open) {
            if (open) {
                panel.removeAttribute('hidden');
                panel.classList.add('is-open');
            } else {
                panel.setAttribute('hidden', '');
                panel.classList.remove('is-open');
            }
            button.setAttribute('aria-expanded', open ? 'true' : 'false');
        }

        setOpen(false);
        button.addEventListener('click', function (event) {
            event.preventDefault();
            setOpen(panel.hasAttribute('hidden'));
        });
        panel.addEventListener('click', function (event) {
            if (event.target && event.target.closest && event.target.closest('a')) setOpen(false);
        });
        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && !panel.hasAttribute('hidden')) {
                setOpen(false);
                button.focus();
            }
        });
        document.addEventListener('click', function (event) {
            if (panel.hasAttribute('hidden')) return;
            if (panel.contains(event.target) || button.contains(event.target)) return;
            setOpen(false);
        });
    });

})();

/* ---------- hosting provider comparison: search and filters ---------- */
(function () {
    var root = document.querySelector('.site-hp-catalogue');
    if (!root) return;
    var search = root.querySelector('[data-hp-search]');
    var band = root.querySelector('[data-hp-band]');
    var payout = root.querySelector('[data-hp-payout]');
    var chips = Array.prototype.slice.call(root.querySelectorAll('[data-hp-recurring]'));
    var cards = Array.prototype.slice.call(root.querySelectorAll('[data-hp-card]'));
    var counter = root.querySelector('[data-hp-count]');
    var empty = root.querySelector('[data-hp-empty]');
    if (!cards.length) return;
    var recurring = 'all';

    function apply() {
        var query = search ? String(search.value || '').trim().toLowerCase() : '';
        var bandValue = band ? band.value : 'all';
        var payoutValue = payout ? payout.value : 'all';
        var shown = 0;
        cards.forEach(function (card) {
            var match = true;
            if (recurring !== 'all' && card.getAttribute('data-recurring') !== recurring) match = false;
            if (bandValue !== 'all' && card.getAttribute('data-band') !== bandValue) match = false;
            if (payoutValue !== 'all' && card.getAttribute('data-payout') !== payoutValue) match = false;
            if (query && (card.getAttribute('data-name') || '').indexOf(query) === -1) match = false;
            if (match) {
                card.removeAttribute('hidden');
                shown += 1;
            } else {
                card.setAttribute('hidden', '');
            }
        });
        if (counter) {
            var template = counter.getAttribute('data-template') || 'Showing {shown} of {total} providers';
            counter.textContent = template.replace('{shown}', String(shown)).replace('{total}', String(cards.length));
        }
        if (empty) {
            if (shown) empty.setAttribute('hidden', '');
            else empty.removeAttribute('hidden');
        }
    }

    chips.forEach(function (chip) {
        chip.addEventListener('click', function () {
            recurring = chip.getAttribute('data-hp-recurring') || 'all';
            chips.forEach(function (other) {
                var on = other === chip;
                other.classList.toggle('is-active', on);
                other.setAttribute('aria-pressed', on ? 'true' : 'false');
            });
            apply();
        });
    });
    if (search) {
        search.addEventListener('input', apply);
        search.addEventListener('search', apply);
    }
    if (band) band.addEventListener('change', apply);
    if (payout) payout.addEventListener('change', apply);
    apply();
})();

/* ---------- Plan comparison: filter, sort, and carry the choice forward ---------- */
(function () {
    var root = document.querySelector('.site-vps-table-wrap');
    if (!root) return;
    var body = root.querySelector('.site-vps-table tbody');
    if (!body) return;
    var rows = Array.prototype.slice.call(body.querySelectorAll('[data-vps-row]'));
    if (!rows.length) return;
    var search = root.querySelector('[data-vps-search]');
    var type = root.querySelector('[data-vps-type]');
    var price = root.querySelector('[data-vps-price]');
    var ram = root.querySelector('[data-vps-ram]');
    var disk = root.querySelector('[data-vps-disk]');
    var cpu = root.querySelector('[data-vps-cpu]');
    var loc = root.querySelector('[data-vps-loc]');
    var counter = root.querySelector('[data-vps-count]');
    var empty = root.querySelector('[data-vps-empty]');
    var sortButtons = Array.prototype.slice.call(root.querySelectorAll('[data-vps-sort]'));
    var sortKey = 'price';
    var sortDir = 1;

    function value(row, key) {
        var raw = row.getAttribute('data-' + key);
        if (raw === null || raw === '') return null;
        var n = parseFloat(raw);
        return isNaN(n) ? null : n;
    }

    function chosen(control) {
        if (!control) return null;
        var v = String(control.value || '');
        if (v === '' || v === 'all') return null;
        return v;
    }

    function applyFilters() {
        var query = search ? String(search.value || '').trim().toLowerCase() : '';
        var typeValue = type ? type.value : 'all';
        var priceMax = chosen(price) === null ? null : parseFloat(chosen(price));
        var ramMin = chosen(ram) === null ? null : parseFloat(chosen(ram));
        var diskMin = chosen(disk) === null ? null : parseFloat(chosen(disk));
        var cpuMin = chosen(cpu) === null ? null : parseFloat(chosen(cpu));
        var locValue = chosen(loc);
        var shown = 0;
        rows.forEach(function (row) {
            var match = true;
            if (typeValue !== 'all' && row.getAttribute('data-type') !== typeValue) match = false;
            if (priceMax !== null) {
                var p = value(row, 'price');
                if (p === null || p > priceMax) match = false;
            }
            if (ramMin !== null) {
                var r = value(row, 'ram');
                if (r === null || r < ramMin) match = false;
            }
            if (diskMin !== null) {
                var d = value(row, 'disk');
                if (d === null || d < diskMin) match = false;
            }
            if (cpuMin !== null) {
                var c = value(row, 'cpu');
                if (c === null || c < cpuMin) match = false;
            }
            if (locValue !== null && row.getAttribute('data-region') !== locValue) match = false;
            if (query && (row.getAttribute('data-name') || '').indexOf(query) === -1) match = false;
            if (match) {
                row.removeAttribute('hidden');
                shown += 1;
            } else {
                row.setAttribute('hidden', '');
            }
        });
        if (counter) {
            var template = counter.getAttribute('data-template') || 'Showing {shown} of {total} plans';
            counter.textContent = template.replace('{shown}', String(shown)).replace('{total}', String(rows.length));
        }
        if (empty) {
            if (shown) empty.setAttribute('hidden', '');
            else empty.removeAttribute('hidden');
        }
    }

    function applySort() {
        var sorted = rows.slice().sort(function (a, b) {
            var av = value(a, sortKey);
            var bv = value(b, sortKey);
            if (av === null && bv === null) return 0;
            if (av === null) return 1;
            if (bv === null) return -1;
            return (av - bv) * sortDir;
        });
        sorted.forEach(function (row) {
            body.appendChild(row);
        });
    }

    function syncAddress() {
        if (!window.URLSearchParams || !window.history || !history.replaceState) return;
        var params = new URLSearchParams();
        if (search && String(search.value || '').trim()) params.set('q', String(search.value).trim());
        if (chosen(type)) params.set('type', chosen(type));
        if (chosen(price)) params.set('price-range', chosen(price));
        if (chosen(ram)) params.set('ram', chosen(ram));
        if (chosen(disk)) params.set('storage', chosen(disk));
        if (chosen(cpu)) params.set('cpu-cores', chosen(cpu));
        if (chosen(loc)) params.set('location', chosen(loc));
        var qs = params.toString();
        history.replaceState(null, '', window.location.pathname + (qs ? '?' + qs : ''));
    }

    sortButtons.forEach(function (button) {
        button.addEventListener('click', function () {
            var key = button.getAttribute('data-vps-sort');
            if (key === sortKey) sortDir = -sortDir;
            else {
                sortKey = key;
                sortDir = 1;
            }
            sortButtons.forEach(function (other) {
                var arrow = other.querySelector('.site-vps-arrow');
                if (!arrow) return;
                arrow.textContent = other === button ? (sortDir === 1 ? '\u2191' : '\u2193') : '\u2195';
            });
            applySort();
        });
    });

    [search, type, price, ram, disk, cpu, loc].forEach(function (control) {
        if (!control) return;
        control.addEventListener('input', function () { applyFilters(); syncAddress(); });
        control.addEventListener('change', function () { applyFilters(); syncAddress(); });
    });

    /* The homepage search panel sends its five choices in the address bar. */
    (function () {
        if (!window.URLSearchParams) return;
        var params = new URLSearchParams(window.location.search);
        function pick(control, names, dir) {
            if (!control) return;
            if (!control.options) {
                for (var k = 0; k < names.length; k += 1) {
                    var raw = params.get(names[k]);
                    if (raw) { control.value = raw; return; }
                }
                return;
            }
            for (var i = 0; i < names.length; i += 1) {
                var wanted = params.get(names[i]);
                if (!wanted) continue;
                var exact = null, nearest = null, target = parseFloat(wanted);
                for (var j = 0; j < control.options.length; j += 1) {
                    var v = control.options[j].value;
                    if (v === wanted) { exact = v; break; }
                    var n = parseFloat(v);
                    if (v === '' || v === 'all' || isNaN(n)) continue;
                    if (dir === 'up' ? n >= target : n <= target) {
                        if (nearest === null || (dir === 'up' ? n < parseFloat(nearest) : n > parseFloat(nearest))) nearest = v;
                    }
                }
                if (exact !== null) { control.value = exact; return; }
                if (nearest !== null) { control.value = nearest; return; }
            }
        }
        pick(search, ['q', 'search']);
        pick(type, ['type']);
        pick(price, ['price-range', 'price'], 'up');
        pick(ram, ['ram'], 'down');
        pick(disk, ['storage', 'disk'], 'down');
        pick(cpu, ['cpu-cores', 'cpu'], 'down');
        pick(loc, ['location', 'loc']);
        if (search && params.get('q')) search.value = params.get('q');
    })();

    applySort();
    applyFilters();
})();

/* ---------- "Set it up": carry the plan into the request form ---------- */
(function () {
    var details = document.querySelector('textarea[name="details"]');
    if (!details) return;
    var arabic = (document.documentElement.getAttribute('lang') || '').indexOf('ar') === 0;

    function line(provider, plan) {
        if (arabic) {
            return 'أراجع خطة ' + plan + ' من ' + provider + ' في صفحة المقارنة، وأريد تجهيزها.';
        }
        return 'I am looking at the ' + plan + ' plan from ' + provider + ' on your comparison page. I would like it set up.';
    }

    function fill(provider, plan) {
        if (!plan) return;
        var text = line(provider, plan);
        var current = String(details.value || '');
        if (!current.trim()) details.value = text;
        else if (current.indexOf(plan) === -1) details.value = current.replace(/\s+$/, '') + '\n' + text;
    }

    Array.prototype.forEach.call(document.querySelectorAll('[data-quote-plan]'), function (link) {
        link.addEventListener('click', function () {
            fill(link.getAttribute('data-quote-provider') || '', link.getAttribute('data-quote-plan') || '');
        });
    });

    if (window.URLSearchParams) {
        var params = new URLSearchParams(window.location.search);
        if (params.get('plan')) fill(params.get('provider') || '', params.get('plan'));
    }
})();

/* The footer year is printed at build time for the static page and then corrected to the
   visitor's own clock, so a page built in December does not show last year in January. */
(function () {
    var year = String(new Date().getFullYear());
    var nodes = document.querySelectorAll('[data-site-year]');
    for (var i = 0; i < nodes.length; i += 1) nodes[i].textContent = year;
})();


/* nav: the submenu opens on hover and on focus, so the link that owns it keeps
   aria-expanded in step with what is actually on screen (aria-expanded sync). */
(function () {
    var groups = document.querySelectorAll('.site-nav-group');
    Array.prototype.forEach.call(groups, function (group) {
        var link = group.querySelector('.site-nav-parent');
        var panel = group.querySelector('.site-nav-panel');
        if (!link || !panel) { return; }
        function set(open) { link.setAttribute('aria-expanded', open ? 'true' : 'false'); }
        group.addEventListener('mouseenter', function () { set(true); });
        group.addEventListener('mouseleave', function () { set(false); });
        group.addEventListener('focusin', function () { set(true); });
        group.addEventListener('focusout', function (event) {
            if (!group.contains(event.relatedTarget)) { set(false); }
        });
        group.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' || event.key === 'Esc') { set(false); }
        });
        set(false);
    });
})();
