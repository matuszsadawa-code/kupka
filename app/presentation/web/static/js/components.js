/**
 * UI Components for Grid Futures Trader
 * Reusable interactive components
 */

// Toast Notification System
class ToastManager {
    constructor() {
        this.container = null;
        this.toasts = new Map();
        this.init();
    }

    init() {
        this.container = document.createElement('div');
        this.container.className = 'toast-container fixed top-4 right-4 z-50 space-y-2';
        document.body.appendChild(this.container);
    }

    show(message, type = 'info', duration = 5000) {
        const id = Date.now() + Math.random();
        const toast = this.createToast(id, message, type);
        
        this.container.appendChild(toast);
        this.toasts.set(id, toast);

        // Animate in
        requestAnimationFrame(() => {
            toast.classList.add('toast-enter');
        });

        // Auto remove
        if (duration > 0) {
            setTimeout(() => this.remove(id), duration);
        }

        return id;
    }

    createToast(id, message, type) {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type} transform translate-x-full transition-transform duration-300 ease-out`;
        
        const icons = {
            success: '✓',
            error: '✕',
            warning: '⚠',
            info: 'ℹ'
        };

        toast.innerHTML = `
            <div class="flex items-center p-4 bg-gray-800 border border-gray-700 rounded-lg shadow-lg min-w-80 max-w-md">
                <div class="flex-shrink-0 w-8 h-8 flex items-center justify-center rounded-full bg-${type === 'success' ? 'green' : type === 'error' ? 'red' : type === 'warning' ? 'yellow' : 'blue'}-500/20">
                    <span class="text-${type === 'success' ? 'green' : type === 'error' ? 'red' : type === 'warning' ? 'yellow' : 'blue'}-400 text-sm font-bold">
                        ${icons[type] || icons.info}
                    </span>
                </div>
                <div class="ml-3 flex-1">
                    <p class="text-sm text-gray-200">${message}</p>
                </div>
                <button class="ml-4 text-gray-400 hover:text-gray-200 transition-colors" onclick="window.toastManager.remove(${id})">
                    <span class="sr-only">Zamknij</span>
                    <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                        <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd"></path>
                    </svg>
                </button>
            </div>
        `;

        return toast;
    }

    remove(id) {
        const toast = this.toasts.get(id);
        if (toast) {
            toast.classList.remove('toast-enter');
            toast.classList.add('toast-exit');
            
            setTimeout(() => {
                if (toast.parentNode) {
                    toast.parentNode.removeChild(toast);
                }
                this.toasts.delete(id);
            }, 300);
        }
    }

    clear() {
        this.toasts.forEach((toast, id) => this.remove(id));
    }
}

// Modal Component
class Modal {
    constructor(options = {}) {
        this.options = {
            title: '',
            content: '',
            size: 'md', // sm, md, lg, xl
            closable: true,
            backdrop: true,
            keyboard: true,
            ...options
        };
        
        this.element = null;
        this.isOpen = false;
        this.onClose = null;
        this.onConfirm = null;
    }

    create() {
        const sizeClasses = {
            sm: 'max-w-md',
            md: 'max-w-lg',
            lg: 'max-w-2xl',
            xl: 'max-w-4xl'
        };

        this.element = document.createElement('div');
        this.element.className = 'modal fixed inset-0 z-50 hidden';
        this.element.innerHTML = `
            <div class="modal-backdrop fixed inset-0 bg-black/50 backdrop-blur-sm transition-opacity"></div>
            <div class="modal-container flex items-center justify-center min-h-screen p-4">
                <div class="modal-content bg-gray-900 border border-gray-700 rounded-xl shadow-2xl ${sizeClasses[this.options.size]} w-full transform transition-all">
                    ${this.options.title ? `
                        <div class="modal-header flex items-center justify-between p-6 border-b border-gray-700">
                            <h3 class="text-lg font-semibold text-white">${this.options.title}</h3>
                            ${this.options.closable ? `
                                <button class="modal-close text-gray-400 hover:text-gray-200 transition-colors">
                                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                                    </svg>
                                </button>
                            ` : ''}
                        </div>
                    ` : ''}
                    <div class="modal-body p-6">
                        ${this.options.content}
                    </div>
                    <div class="modal-footer flex justify-end space-x-3 p-6 border-t border-gray-700">
                        <button class="modal-cancel btn btn-secondary">Anuluj</button>
                        <button class="modal-confirm btn btn-primary">Potwierdź</button>
                    </div>
                </div>
            </div>
        `;

        document.body.appendChild(this.element);
        this.bindEvents();
        return this;
    }

    bindEvents() {
        // Close button
        const closeBtn = this.element.querySelector('.modal-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => this.close());
        }

        // Cancel button
        const cancelBtn = this.element.querySelector('.modal-cancel');
        if (cancelBtn) {
            cancelBtn.addEventListener('click', () => this.close());
        }

        // Confirm button
        const confirmBtn = this.element.querySelector('.modal-confirm');
        if (confirmBtn) {
            confirmBtn.addEventListener('click', () => {
                if (this.onConfirm) {
                    const result = this.onConfirm();
                    if (result !== false) {
                        this.close();
                    }
                } else {
                    this.close();
                }
            });
        }

        // Backdrop click
        if (this.options.backdrop) {
            const backdrop = this.element.querySelector('.modal-backdrop');
            backdrop.addEventListener('click', () => this.close());
        }

        // Keyboard events
        if (this.options.keyboard) {
            document.addEventListener('keydown', this.handleKeydown.bind(this));
        }
    }

    handleKeydown(event) {
        if (this.isOpen && event.key === 'Escape') {
            this.close();
        }
    }

    open() {
        if (!this.element) {
            this.create();
        }

        this.element.classList.remove('hidden');
        this.isOpen = true;
        
        // Animate in
        requestAnimationFrame(() => {
            this.element.querySelector('.modal-backdrop').style.opacity = '1';
            this.element.querySelector('.modal-content').style.transform = 'scale(1)';
        });

        // Focus management
        const firstFocusable = this.element.querySelector('button, input, select, textarea, [tabindex]:not([tabindex="-1"])');
        if (firstFocusable) {
            firstFocusable.focus();
        }

        return this;
    }

    close() {
        if (!this.isOpen) return;

        this.isOpen = false;
        
        // Animate out
        this.element.querySelector('.modal-backdrop').style.opacity = '0';
        this.element.querySelector('.modal-content').style.transform = 'scale(0.95)';
        
        setTimeout(() => {
            this.element.classList.add('hidden');
            if (this.onClose) {
                this.onClose();
            }
        }, 200);

        return this;
    }

    destroy() {
        if (this.element && this.element.parentNode) {
            this.element.parentNode.removeChild(this.element);
        }
        this.element = null;
        this.isOpen = false;
    }

    setContent(content) {
        if (this.element) {
            const body = this.element.querySelector('.modal-body');
            body.innerHTML = content;
        }
        return this;
    }

    setTitle(title) {
        if (this.element) {
            const titleEl = this.element.querySelector('.modal-header h3');
            if (titleEl) {
                titleEl.textContent = title;
            }
        }
        return this;
    }
}

// Loading Spinner Component
class LoadingSpinner {
    constructor(target, options = {}) {
        this.target = typeof target === 'string' ? document.querySelector(target) : target;
        this.options = {
            size: 'md', // sm, md, lg
            color: 'primary',
            overlay: true,
            text: 'Ładowanie...',
            ...options
        };
        this.element = null;
        this.isVisible = false;
    }

    create() {
        const sizeClasses = {
            sm: 'w-4 h-4',
            md: 'w-8 h-8',
            lg: 'w-12 h-12'
        };

        const colorClasses = {
            primary: 'text-primary-500',
            secondary: 'text-gray-400',
            success: 'text-green-500',
            error: 'text-red-500'
        };

        this.element = document.createElement('div');
        this.element.className = `loading-spinner ${this.options.overlay ? 'absolute inset-0 bg-black/20 backdrop-blur-sm' : ''} flex items-center justify-center z-10`;
        
        this.element.innerHTML = `
            <div class="flex flex-col items-center space-y-2">
                <svg class="animate-spin ${sizeClasses[this.options.size]} ${colorClasses[this.options.color]}" fill="none" viewBox="0 0 24 24">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                ${this.options.text ? `<span class="text-sm text-gray-400">${this.options.text}</span>` : ''}
            </div>
        `;

        return this.element;
    }

    show() {
        if (!this.element) {
            this.create();
        }

        if (this.target) {
            // Make target relative if not already positioned
            const position = window.getComputedStyle(this.target).position;
            if (position === 'static') {
                this.target.style.position = 'relative';
            }
            
            this.target.appendChild(this.element);
        }

        this.isVisible = true;
        return this;
    }

    hide() {
        if (this.element && this.element.parentNode) {
            this.element.parentNode.removeChild(this.element);
        }
        this.isVisible = false;
        return this;
    }

    setText(text) {
        if (this.element) {
            const textEl = this.element.querySelector('span');
            if (textEl) {
                textEl.textContent = text;
            }
        }
        return this;
    }
}

// Progress Bar Component
class ProgressBar {
    constructor(target, options = {}) {
        this.target = typeof target === 'string' ? document.querySelector(target) : target;
        this.options = {
            value: 0,
            max: 100,
            color: 'primary',
            size: 'md',
            showText: true,
            animated: true,
            ...options
        };
        this.element = null;
    }

    create() {
        const sizeClasses = {
            sm: 'h-2',
            md: 'h-3',
            lg: 'h-4'
        };

        const colorClasses = {
            primary: 'bg-primary-500',
            secondary: 'bg-gray-500',
            success: 'bg-green-500',
            error: 'bg-red-500',
            warning: 'bg-yellow-500'
        };

        this.element = document.createElement('div');
        this.element.className = 'progress-bar w-full';
        
        this.element.innerHTML = `
            <div class="flex items-center justify-between mb-1">
                ${this.options.showText ? `
                    <span class="text-sm text-gray-400 progress-label"></span>
                    <span class="text-sm text-gray-400 progress-percentage">0%</span>
                ` : ''}
            </div>
            <div class="w-full bg-gray-700 rounded-full ${sizeClasses[this.options.size]}">
                <div class="progress-fill ${colorClasses[this.options.color]} ${sizeClasses[this.options.size]} rounded-full transition-all duration-300 ${this.options.animated ? 'ease-out' : ''}" style="width: 0%"></div>
            </div>
        `;

        if (this.target) {
            this.target.appendChild(this.element);
        }

        return this.element;
    }

    setValue(value, label = '') {
        if (!this.element) {
            this.create();
        }

        const percentage = Math.min(100, Math.max(0, (value / this.options.max) * 100));
        
        const fill = this.element.querySelector('.progress-fill');
        const percentageEl = this.element.querySelector('.progress-percentage');
        const labelEl = this.element.querySelector('.progress-label');

        if (fill) {
            fill.style.width = `${percentage}%`;
        }

        if (percentageEl) {
            percentageEl.textContent = `${Math.round(percentage)}%`;
        }

        if (labelEl && label) {
            labelEl.textContent = label;
        }

        return this;
    }

    setColor(color) {
        if (this.element) {
            const fill = this.element.querySelector('.progress-fill');
            if (fill) {
                // Remove old color classes
                fill.className = fill.className.replace(/bg-\w+-\d+/g, '');
                
                const colorClasses = {
                    primary: 'bg-primary-500',
                    secondary: 'bg-gray-500',
                    success: 'bg-green-500',
                    error: 'bg-red-500',
                    warning: 'bg-yellow-500'
                };
                
                fill.classList.add(colorClasses[color] || colorClasses.primary);
            }
        }
        return this;
    }
}

// Dropdown Component
class Dropdown {
    constructor(trigger, options = {}) {
        this.trigger = typeof trigger === 'string' ? document.querySelector(trigger) : trigger;
        this.options = {
            items: [],
            placement: 'bottom-start',
            offset: 4,
            closeOnClick: true,
            ...options
        };
        this.element = null;
        this.isOpen = false;
        this.onSelect = null;
    }

    create() {
        this.element = document.createElement('div');
        this.element.className = 'dropdown-menu absolute z-50 hidden bg-gray-800 border border-gray-700 rounded-lg shadow-xl py-1 min-w-48';
        
        this.updateItems();
        document.body.appendChild(this.element);
        this.bindEvents();
        
        return this.element;
    }

    updateItems() {
        if (!this.element) return;
        
        this.element.innerHTML = this.options.items.map(item => {
            if (item.type === 'divider') {
                return '<div class="border-t border-gray-700 my-1"></div>';
            }
            
            return `
                <button class="dropdown-item w-full text-left px-4 py-2 text-sm text-gray-200 hover:bg-gray-700 transition-colors flex items-center space-x-2 ${item.disabled ? 'opacity-50 cursor-not-allowed' : ''}" 
                        data-value="${item.value || ''}" 
                        ${item.disabled ? 'disabled' : ''}>
                    ${item.icon ? `<span class="text-gray-400">${item.icon}</span>` : ''}
                    <span>${item.label}</span>
                    ${item.badge ? `<span class="ml-auto px-2 py-1 text-xs bg-gray-600 rounded">${item.badge}</span>` : ''}
                </button>
            `;
        }).join('');
    }

    bindEvents() {
        if (!this.trigger) return;

        this.trigger.addEventListener('click', (e) => {
            e.stopPropagation();
            this.toggle();
        });

        // Close on outside click
        document.addEventListener('click', (e) => {
            if (this.isOpen && !this.element.contains(e.target)) {
                this.close();
            }
        });

        // Handle item clicks
        this.element.addEventListener('click', (e) => {
            const item = e.target.closest('.dropdown-item');
            if (item && !item.disabled) {
                const value = item.dataset.value;
                const label = item.querySelector('span').textContent;
                
                if (this.onSelect) {
                    this.onSelect({ value, label, element: item });
                }
                
                if (this.options.closeOnClick) {
                    this.close();
                }
            }
        });
    }

    position() {
        if (!this.trigger || !this.element) return;

        const triggerRect = this.trigger.getBoundingClientRect();
        const elementRect = this.element.getBoundingClientRect();
        
        let top = triggerRect.bottom + this.options.offset;
        let left = triggerRect.left;

        // Adjust if dropdown would go off screen
        if (left + elementRect.width > window.innerWidth) {
            left = triggerRect.right - elementRect.width;
        }
        
        if (top + elementRect.height > window.innerHeight) {
            top = triggerRect.top - elementRect.height - this.options.offset;
        }

        this.element.style.top = `${top}px`;
        this.element.style.left = `${left}px`;
    }

    open() {
        if (!this.element) {
            this.create();
        }

        this.element.classList.remove('hidden');
        this.position();
        this.isOpen = true;
        
        return this;
    }

    close() {
        if (this.element) {
            this.element.classList.add('hidden');
        }
        this.isOpen = false;
        return this;
    }

    toggle() {
        return this.isOpen ? this.close() : this.open();
    }

    setItems(items) {
        this.options.items = items;
        this.updateItems();
        return this;
    }

    destroy() {
        if (this.element && this.element.parentNode) {
            this.element.parentNode.removeChild(this.element);
        }
        this.element = null;
        this.isOpen = false;
    }
}

// Initialize global components
const toastManager = new ToastManager();

// Make components globally available
window.toastManager = toastManager;
window.Modal = Modal;
window.LoadingSpinner = LoadingSpinner;
window.ProgressBar = ProgressBar;
window.Dropdown = Dropdown;

// Global helper function
window.showToast = (message, type = 'info', duration = 5000) => {
    return toastManager.show(message, type, duration);
};

// Modal Manager - manages multiple modals
class ModalManager {
    constructor() {
        this.modals = new Map();
        this.activeModal = null;
        this.init();
    }

    init() {
        // Setup global modal container
        if (!document.getElementById('modal-container')) {
            const container = document.createElement('div');
            container.id = 'modal-container';
            container.className = 'fixed inset-0 z-50 hidden';
            document.body.appendChild(container);
        }
        
        // Setup keyboard event listener
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.activeModal) {
                this.hide(this.activeModal);
            }
        });
    }

    show(id, options = {}) {
        // Close any existing modal first
        if (this.activeModal) {
            this.hide(this.activeModal);
        }

        let modal = this.modals.get(id);
        if (!modal) {
            modal = new Modal(options);
            this.modals.set(id, modal);
        }

        modal.open();
        this.activeModal = id;
        return modal;
    }

    hide(id) {
        const modal = this.modals.get(id);
        if (modal) {
            modal.close();
            this.activeModal = null;
        }
    }

    destroy(id) {
        const modal = this.modals.get(id);
        if (modal) {
            modal.destroy();
            this.modals.delete(id);
            if (this.activeModal === id) {
                this.activeModal = null;
            }
        }
    }

    destroyAll() {
        this.modals.forEach((modal, id) => {
            modal.destroy();
        });
        this.modals.clear();
        this.activeModal = null;
    }
}

// Loading Manager - manages loading states
class LoadingManager {
    constructor() {
        this.loadingStates = new Map();
        this.globalLoading = false;
    }

    show(target = 'global', options = {}) {
        if (target === 'global') {
            this.showGlobalLoading(options);
        } else {
            this.showElementLoading(target, options);
        }
    }

    hide(target = 'global') {
        if (target === 'global') {
            this.hideGlobalLoading();
        } else {
            this.hideElementLoading(target);
        }
    }

    showGlobalLoading(options = {}) {
        let overlay = document.getElementById('loading-overlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.id = 'loading-overlay';
            overlay.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
            overlay.innerHTML = `
                <div class="bg-gray-800 rounded-lg p-6 flex flex-col items-center">
                    <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-neon-primary"></div>
                    <p class="mt-4 text-white">${options.text || 'Ładowanie...'}</p>
                </div>
            `;
            document.body.appendChild(overlay);
        }
        overlay.classList.remove('hidden');
        this.globalLoading = true;
    }

    hideGlobalLoading() {
        const overlay = document.getElementById('loading-overlay');
        if (overlay) {
            overlay.classList.add('hidden');
        }
        this.globalLoading = false;
    }

    showElementLoading(target, options = {}) {
        const element = typeof target === 'string' ? document.querySelector(target) : target;
        if (!element) return;

        const loadingId = `loading-${Date.now()}`;
        const spinner = new LoadingSpinner(element, { id: loadingId, ...options });
        spinner.show();
        this.loadingStates.set(element, spinner);
    }

    hideElementLoading(target) {
        const element = typeof target === 'string' ? document.querySelector(target) : target;
        if (!element) return;

        const spinner = this.loadingStates.get(element);
        if (spinner) {
            spinner.hide();
            this.loadingStates.delete(element);
        }
    }
}

// Progress Manager - manages progress bars
class ProgressManager {
    constructor() {
        this.progressBars = new Map();
    }

    create(target, options = {}) {
        const element = typeof target === 'string' ? document.querySelector(target) : target;
        if (!element) return null;

        const progressBar = new ProgressBar(element, options);
        this.progressBars.set(element, progressBar);
        return progressBar;
    }

    update(target, value, label = '') {
        const element = typeof target === 'string' ? document.querySelector(target) : target;
        const progressBar = this.progressBars.get(element);
        if (progressBar) {
            progressBar.setValue(value, label);
        }
    }

    remove(target) {
        const element = typeof target === 'string' ? document.querySelector(target) : target;
        const progressBar = this.progressBars.get(element);
        if (progressBar) {
            progressBar.destroy();
            this.progressBars.delete(element);
        }
    }
}

// Dropdown Manager - manages dropdown components
class DropdownManager {
    constructor() {
        this.dropdowns = new Map();
        this.init();
    }

    init() {
        // Close dropdowns when clicking outside
        document.addEventListener('click', (e) => {
            this.dropdowns.forEach((dropdown, element) => {
                if (!element.contains(e.target)) {
                    dropdown.close();
                }
            });
        });
    }

    create(trigger, options = {}) {
        const element = typeof trigger === 'string' ? document.querySelector(trigger) : trigger;
        if (!element) return null;

        const dropdown = new Dropdown(element, options);
        this.dropdowns.set(element, dropdown);
        return dropdown;
    }

    toggle(trigger) {
        const element = typeof trigger === 'string' ? document.querySelector(trigger) : trigger;
        const dropdown = this.dropdowns.get(element);
        if (dropdown) {
            dropdown.toggle();
        }
    }

    close(trigger) {
        const element = typeof trigger === 'string' ? document.querySelector(trigger) : trigger;
        const dropdown = this.dropdowns.get(element);
        if (dropdown) {
            dropdown.close();
        }
    }

    closeAll() {
        this.dropdowns.forEach(dropdown => dropdown.close());
    }

    destroy(trigger) {
        const element = typeof trigger === 'string' ? document.querySelector(trigger) : trigger;
        const dropdown = this.dropdowns.get(element);
        if (dropdown) {
            dropdown.destroy();
            this.dropdowns.delete(element);
        }
    }
}

// Export managers globally
window.ModalManager = ModalManager;
window.LoadingManager = LoadingManager;
window.ProgressManager = ProgressManager;
window.DropdownManager = DropdownManager;