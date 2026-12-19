/* Nawar IT Solutions - static site behaviour: category filters and the request form.
   The pages are pre-rendered HTML; this file adds only the two interactive parts. */
(function () {
    'use strict';

    var site = window.NAWAR_SITE || { email: '', whatsappDigits: '' };

    /* ---------- category filters ---------- */

    Array.prototype.forEach.call(document.querySelectorAll('.site-filters'), function (group) {
        var scope = group.parentNode;
        var grid = scope.querySelector('.site-grid');
        var counter = scope.querySelector('.site-result-count');
        var chips = Array.prototype.slice.call(group.querySelectorAll('.site-chip'));
        var cards = grid ? Array.prototype.slice.call(grid.querySelectorAll('.site-service-card')) : [];
        var total = cards.length;

        chips.forEach(function (chip) {
            chip.addEventListener('click', function () {
                var category = chip.getAttribute('data-category') || 'all';
                chips.forEach(function (other) {
                    var active = other === chip;
                    other.classList.toggle('is-active', active);
                    other.setAttribute('aria-pressed', active ? 'true' : 'false');
                });
                var shown = 0;
                cards.forEach(function (card) {
                    var match = category === 'all' || card.getAttribute('data-category') === category;
                    if (match) {
                        card.removeAttribute('hidden');
                        shown += 1;
                    } else {
                        card.setAttribute('hidden', '');
                    }
                });
                if (counter) {
                    var label = chip.getAttribute('data-label') || '';
                    counter.textContent =
                        'Showing ' + shown + ' of ' + total + ' services' +
                        (category === 'all' ? '' : ' in ' + label);
                }
            });
        });
    });

    /* ---------- request form ---------- */

    var section = document.getElementById('request');
    if (!section) return;

    var initialMarkup = section.innerHTML;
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
        return 'Service: ' + values.service + '\n' +
            'Name: ' + values.name + '\n' +
            'Email: ' + values.email + '\n' +
            'Company: ' + (values.company || 'Not provided') + '\n' +
            'Preferred contact: ' + values.method + '\n\n' +
            'Project details:\n' + values.details;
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
            showError(nameInput, 'Enter your name.');
            ok = false;
        }
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) {
            showError(emailInput, 'Enter a valid email address.');
            ok = false;
        }
        if (!values.service) {
            showError(serviceInput, 'Choose the service you need.');
            ok = false;
        }
        if (values.details.length < 10) {
            showError(detailsInput, 'Add a few lines about the server or project.');
            ok = false;
        }
        if (!ok) return;

        var message = buildMessage(values);
        var subject = 'Service request: ' + values.service.split(' — ')[0];
        var rows = [
            ['Service', values.service],
            ['Name', values.name],
            ['Email', values.email]
        ];
        if (values.company) rows.push(['Company', values.company]);
        rows.push(['Preferred contact', values.method]);
        rows.push(['Project details', values.details]);

        var summary = rows.map(function (row) {
            var valueClass = row[0] === 'Project details' ? ' class="site-summary-details"' : '';
            return '<div><dt>' + escapeHtml(row[0]) + '</dt><dd' + valueClass + '>' +
                escapeHtml(row[1]) + '</dd></div>';
        }).join('');

        section.innerHTML =
            '<h2 class="site-h3" id="site-request-sent">Your request is ready to send</h2>' +
            '<p class="site-form-intro">This page cannot send messages by itself. Use WhatsApp or email below and the whole request arrives as written.</p>' +
            '<dl class="site-summary">' + summary + '</dl>' +
            '<div class="site-form-actions">' +
            '<a class="site-btn site-btn-accent" target="_blank" rel="noreferrer" href="https://wa.me/' +
            encodeURIComponent(site.whatsappDigits) + '?text=' + encodeURIComponent(message) + '">Send on WhatsApp</a>' +
            '<a class="site-btn site-btn-primary" href="mailto:' + encodeURIComponent(site.email) +
            '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(message) + '">Send by email</a>' +
            '<button type="button" class="site-btn site-btn-ghost" data-edit-request>Edit request</button>' +
            '</div>';

        var edit = section.querySelector('[data-edit-request]');
        if (edit) {
            edit.addEventListener('click', function () {
                section.innerHTML = initialMarkup;
                bindForm();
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

        function start() {
            stop();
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

/* Mobile header drawer */
(function () {
    var toggle = document.querySelector('[data-site-menu-toggle]');
    var menu = document.getElementById('site-menu');
    if (!toggle || !menu) return;

    function setOpen(open) {
        menu.hidden = !open;
        menu.classList.toggle('is-open', open);
        toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    toggle.addEventListener('click', function () {
        setOpen(menu.hidden);
    });
    menu.addEventListener('click', function (event) {
        if (event.target.closest('a')) setOpen(false);
    });
    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && !menu.hidden) {
            setOpen(false);
            toggle.focus();
        }
    });
    window.addEventListener('resize', function () {
        if (window.innerWidth >= 768 && !menu.hidden) setOpen(false);
    });
})();
