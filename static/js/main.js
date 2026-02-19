// Autotask Tracker Custom JavaScript

document.addEventListener('DOMContentLoaded', function() {
    const themeToggle = document.getElementById('themeToggle');
    const themeToggleIcon = document.getElementById('themeToggleIcon');

    const getStoredTheme = function() {
        try {
            return localStorage.getItem('theme');
        } catch (error) {
            return null;
        }
    };

    const setStoredTheme = function(theme) {
        try {
            localStorage.setItem('theme', theme);
        } catch (error) {
            // Storage might be blocked; fall back to runtime-only theme.
        }
    };

    const getPreferredTheme = function() {
        const storedTheme = getStoredTheme();
        if (storedTheme === 'light' || storedTheme === 'dark') {
            return storedTheme;
        }

        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            return 'dark';
        }

        return 'light';
    };

    const setTheme = function(theme) {
        document.documentElement.setAttribute('data-bs-theme', theme);

        if (themeToggle) {
            themeToggle.setAttribute('aria-pressed', theme === 'dark');
            themeToggle.classList.remove('btn-outline-dark', 'btn-outline-light', 'btn-outline-secondary');
            themeToggle.classList.add(theme === 'dark' ? 'btn-outline-light' : 'btn-outline-dark');
        }

        if (themeToggleIcon) {
            themeToggleIcon.classList.toggle('bi-moon-stars', theme !== 'dark');
            themeToggleIcon.classList.toggle('bi-sun', theme === 'dark');
        }
    };

    const initialTheme = getPreferredTheme();
    setTheme(initialTheme);

    if (themeToggle) {
        themeToggle.addEventListener('click', function() {
            const currentTheme = document.documentElement.getAttribute('data-bs-theme') === 'dark' ? 'dark' : 'light';
            const nextTheme = currentTheme === 'dark' ? 'light' : 'dark';
            setStoredTheme(nextTheme);
            setTheme(nextTheme);
        });
    }

    if (window.matchMedia) {
        const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
        mediaQuery.addEventListener('change', function(event) {
            const storedTheme = getStoredTheme();
            if (!storedTheme) {
                setTheme(event.matches ? 'dark' : 'light');
            }
        });
    }

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Initialize Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize Bootstrap popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Add confirmation to delete buttons
    const deleteButtons = document.querySelectorAll('[data-confirm-delete]');
    deleteButtons.forEach(function(button) {
        button.addEventListener('click', function(e) {
            const message = this.dataset.confirmDelete || 'Are you sure you want to delete this item?';
            if (!confirm(message)) {
                e.preventDefault();
                return false;
            }
        });
    });

    // Add loading state to submit buttons
    const forms = document.querySelectorAll('form[data-loading]');
    forms.forEach(function(form) {
        form.addEventListener('submit', function() {
            const submitBtn = this.querySelector('button[type="submit"]');
            if (submitBtn && !submitBtn.classList.contains('loading')) {
                submitBtn.classList.add('loading');
                submitBtn.disabled = true;
            }
        });
    });

    // Table row click to navigate
    const clickableRows = document.querySelectorAll('tr[data-href]');
    clickableRows.forEach(function(row) {
        row.style.cursor = 'pointer';
        row.addEventListener('click', function(e) {
            // Don't navigate if clicking on a link or button
            if (e.target.tagName !== 'A' && e.target.tagName !== 'BUTTON' && !e.target.closest('a') && !e.target.closest('button')) {
                window.location.href = this.dataset.href;
            }
        });
    });
});

// Confirm before deleting
function confirmDelete(message) {
    return confirm(message || 'Are you sure you want to delete this item?');
}

// Form validation helper
function validateTimeEntry() {
    const hours = document.getElementById('id_hours');
    if (hours && hours.value <= 0) {
        alert('Hours must be greater than 0');
        return false;
    }
    return true;
}

// Calculate billable amount on hours input
function calculateBillableAmount() {
    const hoursInput = document.getElementById('id_hours');
    const rateInput = document.getElementById('id_hourly_rate');
    const amountDisplay = document.getElementById('billable_amount_display');

    if (hoursInput && rateInput && amountDisplay) {
        const hours = parseFloat(hoursInput.value) || 0;
        const rate = parseFloat(rateInput.value) || 0;
        const amount = hours * rate;
        amountDisplay.textContent = '$' + amount.toFixed(2);
    }
}

// Debounce function for search inputs
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Auto-submit search forms with debounce
const searchInputs = document.querySelectorAll('input[data-auto-submit]');
searchInputs.forEach(function(input) {
    input.addEventListener('input', debounce(function() {
        this.form.submit();
    }, 500));
});

// Smooth scroll to top
function scrollToTop() {
    window.scrollTo({
        top: 0,
        behavior: 'smooth'
    });
}
