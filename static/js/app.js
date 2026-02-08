/**
 * Master OL - Main Application JavaScript
 * Fixed & Enhanced Version
 */

// Theme Management
const ThemeManager = {
    init() {
        this.themeToggle = document.querySelector('.theme-toggle');
        this.icon = this.themeToggle?.querySelector('i');
        
        const savedTheme = localStorage.getItem('theme') || 'light';
        this.setTheme(savedTheme);
        
        if (this.themeToggle) {
            this.themeToggle.addEventListener('click', () => this.toggle());
        }
    },
    
    setTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('theme', theme);
        this.updateIcon(theme);
    },
    
    toggle() {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        this.setTheme(newTheme);
    },
    
    updateIcon(theme) {
        if (this.icon) {
            this.icon.className = theme === 'dark' ? 'bi bi-sun' : 'bi bi-moon';
        }
    }
};

// Sidebar Management
const SidebarManager = {
    init() {
        this.sidebar = document.querySelector('.sidebar');
        this.toggleBtn = document.querySelector('.mobile-menu-toggle');
        
        if (this.toggleBtn) {
            this.toggleBtn.addEventListener('click', () => this.toggle());
        }
        
        // Close on escape
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.sidebar?.classList.contains('show')) {
                this.close();
            }
        });
        
        // Close on outside click
        document.addEventListener('click', (e) => {
            if (window.innerWidth <= 1024 && 
                this.sidebar?.classList.contains('show') &&
                !this.sidebar.contains(e.target) &&
                !this.toggleBtn?.contains(e.target)) {
                this.close();
            }
        });
    },
    
    toggle() {
        if (this.sidebar?.classList.contains('show')) {
            this.close();
        } else {
            this.open();
        }
    },
    
    open() {
        this.sidebar?.classList.add('show');
        document.body.style.overflow = 'hidden';
    },
    
    close() {
        this.sidebar?.classList.remove('show');
        document.body.style.overflow = '';
    }
};

// User Menu Management
const UserMenuManager = {
    init() {
        this.toggle = document.querySelector('.user-menu-toggle');
        this.dropdown = document.querySelector('.user-menu-dropdown');
        
        if (this.toggle && this.dropdown) {
            this.toggle.addEventListener('click', (e) => {
                e.stopPropagation();
                this.dropdown.classList.toggle('show');
            });
            
            // Close on outside click
            document.addEventListener('click', (e) => {
                if (!this.toggle.contains(e.target) && !this.dropdown.contains(e.target)) {
                    this.dropdown.classList.remove('show');
                }
            });
            
            // Close on escape
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape') {
                    this.dropdown.classList.remove('show');
                }
            });
        }
    }
};

// Form Validation
const FormValidator = {
    init() {
        document.querySelectorAll('form[data-validate]').forEach(form => {
            form.addEventListener('submit', (e) => this.validate(form, e));
        });
    },
    
    validate(form, event) {
        let isValid = true;
        
        // Clear previous errors
        form.querySelectorAll('.form-error').forEach(error => error.remove());
        form.querySelectorAll('.form-control').forEach(input => {
            input.classList.remove('is-invalid');
        });
        
        // Validate required fields
        form.querySelectorAll('[required]').forEach(input => {
            if (!input.value.trim()) {
                isValid = false;
                this.showError(input, 'Bu sahə məcburidir');
            }
        });
        
        // Validate email
        form.querySelectorAll('input[type="email"]').forEach(input => {
            if (input.value && !this.isValidEmail(input.value)) {
                isValid = false;
                this.showError(input, 'Düzgün e-poçt ünvanı daxil edin');
            }
        });
        
        // Validate phone
        form.querySelectorAll('input[type="tel"]').forEach(input => {
            if (input.value && !this.isValidPhone(input.value)) {
                isValid = false;
                this.showError(input, 'Düzgün telefon nömrəsi daxil edin');
            }
        });
        
        // Validate password match
        const password = form.querySelector('input[name="password"]');
        const confirmPassword = form.querySelector('input[name="confirm_password"]');
        if (password && confirmPassword && password.value !== confirmPassword.value) {
            isValid = false;
            this.showError(confirmPassword, 'Şifrələr uyğun gəlmir');
        }
        
        if (!isValid) {
            event.preventDefault();
            const firstError = form.querySelector('.is-invalid');
            if (firstError) {
                firstError.focus();
                firstError.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        }
        
        return isValid;
    },
    
    showError(input, message) {
        input.classList.add('is-invalid');
        const error = document.createElement('div');
        error.className = 'form-error';
        error.textContent = message;
        input.parentNode.appendChild(error);
    },
    
    isValidEmail(email) {
        return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
    },
    
    isValidPhone(phone) {
        return /^[\d\s\+\-\(\)]+$/.test(phone) && phone.replace(/\D/g, '').length >= 9;
    }
};

// Alert Management
const AlertManager = {
    show(message, type = 'info', duration = 5000) {
        const alertContainer = this.getOrCreateContainer();
        
        const alert = document.createElement('div');
        alert.className = `alert alert-${type}`;
        alert.style.cssText = 'animation: slideIn 0.3s ease-out;';
        
        const icons = {
            success: 'check-circle',
            error: 'x-circle',
            warning: 'exclamation-triangle',
            info: 'info-circle'
        };
        
        alert.innerHTML = `
            <i class="bi bi-${icons[type] || 'info-circle'} alert-icon"></i>
            <div class="alert-content">${message}</div>
            <button class="btn btn-sm btn-outline" onclick="this.parentElement.remove()" style="margin-left: auto;">
                <i class="bi bi-x"></i>
            </button>
        `;
        
        alertContainer.appendChild(alert);
        
        if (duration > 0) {
            setTimeout(() => {
                alert.style.animation = 'slideOut 0.3s ease-in';
                setTimeout(() => alert.remove(), 300);
            }, duration);
        }
    },
    
    getOrCreateContainer() {
        let container = document.getElementById('alert-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'alert-container';
            container.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                z-index: 10000;
                display: flex;
                flex-direction: column;
                gap: 0.5rem;
                max-width: 400px;
            `;
            document.body.appendChild(container);
        }
        return container;
    }
};

// File Upload Preview
const FilePreview = {
    init() {
        document.querySelectorAll('input[type="file"]').forEach(input => {
            input.addEventListener('change', (e) => this.preview(e.target));
        });
    },
    
    preview(input) {
        const file = input.files[0];
        if (!file) return;
        
        const previewContainer = input.parentNode.querySelector('.file-preview') || this.createPreviewContainer(input);
        
        if (file.type.startsWith('image/')) {
            const reader = new FileReader();
            reader.onload = (e) => {
                previewContainer.innerHTML = `<img src="${e.target.result}" alt="Preview" style="max-width: 200px; max-height: 200px; border-radius: var(--radius-md);">`;
            };
            reader.readAsDataURL(file);
        } else {
            previewContainer.innerHTML = `
                <div style="display: flex; align-items: center; gap: 0.5rem; padding: 0.75rem; background: var(--bg-tertiary); border-radius: var(--radius-md);">
                    <i class="bi bi-file-earmark"></i>
                    <span>${file.name}</span>
                    <small style="color: var(--text-muted);">(${this.formatFileSize(file.size)})</small>
                </div>
            `;
        }
    },
    
    createPreviewContainer(input) {
        const container = document.createElement('div');
        container.className = 'file-preview';
        container.style.marginTop = '0.5rem';
        input.parentNode.appendChild(container);
        return container;
    },
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
    }
};

// Confirmation Dialog
const ConfirmDialog = {
    show(message, onConfirm) {
        const overlay = document.createElement('div');
        overlay.className = 'modal-overlay';
        overlay.style.zIndex = '10000';
        
        const modal = document.createElement('div');
        modal.className = 'modal';
        modal.style.maxWidth = '400px';
        
        modal.innerHTML = `
            <div class="modal-header">
                <h5 class="modal-title">Təsdiq</h5>
            </div>
            <div class="modal-body">
                <p>${message}</p>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" data-action="cancel">Ləğv et</button>
                <button class="btn btn-error" data-action="confirm">Təsdiq et</button>
            </div>
        `;
        
        overlay.appendChild(modal);
        document.body.appendChild(overlay);
        
        modal.querySelector('[data-action="cancel"]').addEventListener('click', () => {
            overlay.remove();
        });
        
        modal.querySelector('[data-action="confirm"]').addEventListener('click', () => {
            onConfirm();
            overlay.remove();
        });
        
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) {
                overlay.remove();
            }
        });
    }
};

// AJAX Helper
const Ajax = {
    async request(url, options = {}) {
        const defaults = {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            },
        };
        
        const config = { ...defaults, ...options };
        
        // Add CSRF token if available
        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
        if (csrfToken) {
            config.headers['X-CSRF-Token'] = csrfToken;
        }
        
        try {
            const response = await fetch(url, config);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                return await response.json();
            }
            
            return await response.text();
        } catch (error) {
            console.error('AJAX Error:', error);
            AlertManager.show('Xəta baş verdi. Zəhmət olmasa yenidən cəhd edin.', 'error');
            throw error;
        }
    },
    
    get(url) {
        return this.request(url);
    },
    
    post(url, data) {
        return this.request(url, {
            method: 'POST',
            body: JSON.stringify(data),
        });
    },
    
    put(url, data) {
        return this.request(url, {
            method: 'PUT',
            body: JSON.stringify(data),
        });
    },
    
    delete(url) {
        return this.request(url, {
            method: 'DELETE',
        });
    }
};

// Smooth Scroll
const SmoothScroll = {
    init() {
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', (e) => {
                const href = anchor.getAttribute('href');
                if (href === '#') return;
                
                const target = document.querySelector(href);
                if (target) {
                    e.preventDefault();
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });
    }
};

// Auto-hide Flash Messages
const FlashMessages = {
    init() {
        document.querySelectorAll('.alert').forEach(alert => {
            setTimeout(() => {
                alert.style.animation = 'slideOut 0.3s ease-in';
                setTimeout(() => alert.remove(), 300);
            }, 5000);
        });
    }
};

// Tooltip
const Tooltip = {
    init() {
        document.querySelectorAll('[data-tooltip]').forEach(element => {
            element.addEventListener('mouseenter', (e) => this.show(e.target));
            element.addEventListener('mouseleave', () => this.hide());
        });
    },
    
    show(element) {
        const text = element.dataset.tooltip;
        if (!text) return;
        
        const tooltip = document.createElement('div');
        tooltip.className = 'tooltip';
        tooltip.textContent = text;
        tooltip.style.cssText = `
            position: absolute;
            background: var(--text-primary);
            color: var(--bg-primary);
            padding: 0.5rem 0.75rem;
            border-radius: var(--radius-md);
            font-size: 0.8125rem;
            z-index: 10000;
            pointer-events: none;
            white-space: nowrap;
        `;
        
        document.body.appendChild(tooltip);
        
        const rect = element.getBoundingClientRect();
        tooltip.style.top = `${rect.top - tooltip.offsetHeight - 8}px`;
        tooltip.style.left = `${rect.left + (rect.width - tooltip.offsetWidth) / 2}px`;
    },
    
    hide() {
        document.querySelectorAll('.tooltip').forEach(tooltip => tooltip.remove());
    }
};

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateX(100%);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }
    
    @keyframes slideOut {
        from {
            opacity: 1;
            transform: translateX(0);
        }
        to {
            opacity: 0;
            transform: translateX(100%);
        }
    }
    
    .form-control.is-invalid {
        border-color: var(--error) !important;
        box-shadow: 0 0 0 3px var(--error-light) !important;
    }
    
    .form-error {
        color: var(--error);
        font-size: 0.75rem;
        margin-top: 0.25rem;
    }
`;
document.head.appendChild(style);

// Initialize all modules when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    ThemeManager.init();
    SidebarManager.init();
    UserMenuManager.init();
    FormValidator.init();
    FilePreview.init();
    SmoothScroll.init();
    FlashMessages.init();
    Tooltip.init();
});

// Export for use in other scripts
window.AlertManager = AlertManager;
window.ConfirmDialog = ConfirmDialog;
window.Ajax = Ajax;
