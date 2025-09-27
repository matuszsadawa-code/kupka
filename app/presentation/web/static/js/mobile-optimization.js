// Mobile Optimization and Responsive Design
class MobileOptimization {
    constructor() {
        this.isMobile = false;
        this.isTablet = false;
        this.orientation = 'portrait';
        this.touchStartX = 0;
        this.touchStartY = 0;
        this.touchEndX = 0;
        this.touchEndY = 0;
        
        this.init();
    }

    init() {
        this.detectDevice();
        this.setupViewport();
        this.setupTouchHandlers();
        this.setupOrientationHandlers();
        this.setupResizeHandlers();
        this.optimizeForMobile();
        this.setupSwipeGestures();
        this.setupPullToRefresh();
    }

    detectDevice() {
        const userAgent = navigator.userAgent.toLowerCase();
        const width = window.innerWidth;
        
        // Detect mobile devices
        this.isMobile = /android|webos|iphone|ipad|ipod|blackberry|iemobile|opera mini/i.test(userAgent) || width <= 768;
        this.isTablet = /ipad|android(?!.*mobile)/i.test(userAgent) || (width > 768 && width <= 1024);
        
        // Add classes to body
        document.body.classList.toggle('is-mobile', this.isMobile);
        document.body.classList.toggle('is-tablet', this.isTablet);
        document.body.classList.toggle('is-desktop', !this.isMobile && !this.isTablet);
        
        // Detect touch capability
        const hasTouch = 'ontouchstart' in window || navigator.maxTouchPoints > 0;
        document.body.classList.toggle('has-touch', hasTouch);
    }

    setupViewport() {
        // Ensure proper viewport meta tag
        let viewport = document.querySelector('meta[name="viewport"]');
        if (!viewport) {
            viewport = document.createElement('meta');
            viewport.name = 'viewport';
            document.head.appendChild(viewport);
        }
        
        viewport.content = 'width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover';
        
        // Prevent zoom on input focus (iOS)
        if (this.isMobile) {
            const inputs = document.querySelectorAll('input, select, textarea');
            inputs.forEach(input => {
                input.addEventListener('focus', this.preventZoomOnFocus.bind(this));
                input.addEventListener('blur', this.restoreZoomOnBlur.bind(this));
            });
        }
    }

    setupTouchHandlers() {
        // Improve touch responsiveness
        document.addEventListener('touchstart', this.handleTouchStart.bind(this), { passive: true });
        document.addEventListener('touchmove', this.handleTouchMove.bind(this), { passive: false });
        document.addEventListener('touchend', this.handleTouchEnd.bind(this), { passive: true });
        
        // Prevent default touch behaviors where needed
        document.addEventListener('touchmove', (e) => {
            // Prevent pull-to-refresh on certain elements
            const target = e.target.closest('.no-pull-refresh, .chart-container, .table-container');
            if (target) {
                e.preventDefault();
            }
        }, { passive: false });
    }

    setupOrientationHandlers() {
        // Handle orientation changes
        window.addEventListener('orientationchange', this.handleOrientationChange.bind(this));
        window.addEventListener('resize', this.handleResize.bind(this));
        
        // Initial orientation
        this.updateOrientation();
    }

    setupResizeHandlers() {
        let resizeTimeout;
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimeout);
            resizeTimeout = setTimeout(() => {
                this.handleResize();
            }, 250);
        });
    }

    optimizeForMobile() {
        if (!this.isMobile) return;
        
        // Optimize tables for mobile
        this.optimizeTables();
        
        // Optimize forms for mobile
        this.optimizeForms();
        
        // Optimize navigation for mobile
        this.optimizeNavigation();
        
        // Optimize charts for mobile
        this.optimizeCharts();
        
        // Setup mobile-specific interactions
        this.setupMobileInteractions();
    }

    optimizeTables() {
        const tables = document.querySelectorAll('table');
        tables.forEach(table => {
            // Wrap tables in scrollable container
            if (!table.closest('.table-responsive')) {
                const wrapper = document.createElement('div');
                wrapper.className = 'table-responsive';
                table.parentNode.insertBefore(wrapper, table);
                wrapper.appendChild(table);
            }
            
            // Add mobile-specific classes
            table.classList.add('table-mobile');
            
            // Convert to card layout on very small screens
            if (window.innerWidth <= 480) {
                this.convertTableToCards(table);
            }
        });
    }

    convertTableToCards(table) {
        if (table.classList.contains('table-cards')) return;
        
        const headers = Array.from(table.querySelectorAll('thead th')).map(th => th.textContent.trim());
        const rows = table.querySelectorAll('tbody tr');
        
        rows.forEach(row => {
            const cells = row.querySelectorAll('td');
            cells.forEach((cell, index) => {
                if (headers[index]) {
                    cell.setAttribute('data-label', headers[index]);
                }
            });
        });
        
        table.classList.add('table-cards');
    }

    optimizeForms() {
        const forms = document.querySelectorAll('form');
        forms.forEach(form => {
            // Add mobile-friendly classes
            form.classList.add('form-mobile');
            
            // Optimize input types for mobile keyboards
            const inputs = form.querySelectorAll('input');
            inputs.forEach(input => {
                this.optimizeInputForMobile(input);
            });
            
            // Group related fields
            this.groupFormFields(form);
        });
    }

    optimizeInputForMobile(input) {
        const type = input.type;
        const name = input.name.toLowerCase();
        
        // Set appropriate input types for mobile keyboards
        if (name.includes('email')) {
            input.type = 'email';
        } else if (name.includes('phone') || name.includes('tel')) {
            input.type = 'tel';
        } else if (name.includes('url') || name.includes('website')) {
            input.type = 'url';
        } else if (name.includes('number') || name.includes('amount') || name.includes('price')) {
            input.type = 'number';
            input.inputMode = 'decimal';
        }
        
        // Add autocomplete attributes
        if (name.includes('email')) {
            input.autocomplete = 'email';
        } else if (name.includes('name')) {
            input.autocomplete = 'name';
        }
        
        // Prevent zoom on focus
        if (this.isMobile && input.type === 'number') {
            input.addEventListener('focus', () => {
                input.style.fontSize = '16px';
            });
        }
    }

    groupFormFields(form) {
        // Group related fields in mobile-friendly sections
        const fieldGroups = form.querySelectorAll('.form-group, .field-group');
        fieldGroups.forEach(group => {
            group.classList.add('mobile-field-group');
        });
    }

    optimizeNavigation() {
        const nav = document.querySelector('.sidebar, .navigation');
        if (!nav) return;
        
        // Convert to mobile menu
        if (this.isMobile) {
            nav.classList.add('mobile-nav');
            
            // Create mobile menu toggle
            this.createMobileMenuToggle();
            
            // Setup mobile menu behavior
            this.setupMobileMenu();
            
            // Setup enhanced mobile navigation
            this.setupMobileNavigation();
        }
    }
    
    setupMobileNavigation() {
        const mobileMenuToggle = document.getElementById('mobile-menu-toggle');
        const sidebar = document.querySelector('.sidebar');
        const overlay = document.getElementById('mobile-nav-overlay');
        
        if (mobileMenuToggle && sidebar) {
            // Toggle mobile menu
            mobileMenuToggle.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                this.toggleMobileNav();
            });
            
            // Close on overlay click
            if (overlay) {
                overlay.addEventListener('click', () => {
                    this.closeMobileNav();
                });
            }
            
            // Close on escape key
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape' && sidebar.classList.contains('open')) {
                    this.closeMobileNav();
                }
            });
            
            // Close when clicking nav links on mobile
            const navLinks = sidebar.querySelectorAll('.nav-link');
            navLinks.forEach(link => {
                link.addEventListener('click', () => {
                    if (window.innerWidth <= 768) {
                        setTimeout(() => this.closeMobileNav(), 150);
                    }
                });
            });
            
            // Handle swipe gestures
            this.setupSwipeGestures(sidebar, overlay);
            
            // Prevent body scroll when menu is open
            this.preventBodyScroll();
        }
    }
    
    toggleMobileNav() {
        const sidebar = document.querySelector('.sidebar');
        const overlay = document.getElementById('mobile-nav-overlay');
        const toggle = document.getElementById('mobile-menu-toggle');
        
        const isOpen = sidebar.classList.contains('open');
        
        if (isOpen) {
            this.closeMobileNav();
        } else {
            this.openMobileNav();
        }
    }
    
    openMobileNav() {
        const sidebar = document.querySelector('.sidebar');
        const overlay = document.getElementById('mobile-nav-overlay');
        const toggle = document.getElementById('mobile-menu-toggle');
        
        sidebar.classList.add('open');
        toggle.classList.add('active');
        document.body.classList.add('mobile-nav-open');
        
        if (overlay) {
            overlay.classList.add('active');
        }
        
        // Animate in
        requestAnimationFrame(() => {
            sidebar.style.transform = 'translateX(0)';
        });
    }
    
    closeMobileNav() {
        const sidebar = document.querySelector('.sidebar');
        const overlay = document.getElementById('mobile-nav-overlay');
        const toggle = document.getElementById('mobile-menu-toggle');
        
        sidebar.classList.remove('open');
        toggle.classList.remove('active');
        document.body.classList.remove('mobile-nav-open');
        
        if (overlay) {
            overlay.classList.remove('active');
        }
        
        // Animate out
        sidebar.style.transform = 'translateX(-100%)';
    }
    
    setupSwipeGestures(sidebar, overlay) {
        let startX = 0;
        let currentX = 0;
        let isDragging = false;
        
        // Touch events for swipe to open/close
        document.addEventListener('touchstart', (e) => {
            startX = e.touches[0].clientX;
            
            // Allow swipe from left edge to open
            if (startX < 20 && !sidebar.classList.contains('open')) {
                isDragging = true;
            }
            
            // Allow swipe from anywhere to close when open
            if (sidebar.classList.contains('open')) {
                isDragging = true;
            }
        });
        
        document.addEventListener('touchmove', (e) => {
            if (!isDragging) return;
            
            currentX = e.touches[0].clientX;
            const deltaX = currentX - startX;
            
            if (sidebar.classList.contains('open')) {
                // Closing gesture (swipe left)
                if (deltaX < -50) {
                    this.showSwipeIndicator('left');
                }
            } else {
                // Opening gesture (swipe right from edge)
                if (deltaX > 50 && startX < 20) {
                    this.showSwipeIndicator('right');
                }
            }
        });
        
        document.addEventListener('touchend', (e) => {
            if (!isDragging) return;
            
            const deltaX = currentX - startX;
            
            if (sidebar.classList.contains('open')) {
                // Close if swiped left significantly
                if (deltaX < -100) {
                    this.closeMobileNav();
                }
            } else {
                // Open if swiped right from edge
                if (deltaX > 100 && startX < 20) {
                    this.openMobileNav();
                }
            }
            
            isDragging = false;
            this.hideSwipeIndicators();
        });
    }
    
    showSwipeIndicator(direction) {
        const indicator = document.querySelector(`.swipe-indicator.${direction}`);
        if (indicator) {
            indicator.classList.add('active');
        }
    }
    
    hideSwipeIndicators() {
        const indicators = document.querySelectorAll('.swipe-indicator');
        indicators.forEach(indicator => {
            indicator.classList.remove('active');
        });
    }
    
    preventBodyScroll() {
        // Prevent body scroll when mobile nav is open
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                if (mutation.attributeName === 'class') {
                    const hasNavOpen = document.body.classList.contains('mobile-nav-open');
                    document.body.style.overflow = hasNavOpen ? 'hidden' : '';
                }
            });
        });
        
        observer.observe(document.body, {
            attributes: true,
            attributeFilter: ['class']
        });
    }

    createMobileMenuToggle() {
        if (document.querySelector('.mobile-menu-toggle')) return;
        
        const toggle = document.createElement('button');
        toggle.className = 'mobile-menu-toggle';
        toggle.innerHTML = `
            <span class="hamburger">
                <span></span>
                <span></span>
                <span></span>
            </span>
        `;
        
        const header = document.querySelector('.topbar, header');
        if (header) {
            header.appendChild(toggle);
        }
        
        toggle.addEventListener('click', this.toggleMobileMenu.bind(this));
    }

    setupMobileMenu() {
        const nav = document.querySelector('.sidebar, .navigation');
        if (!nav) return;
        
        // Close menu when clicking outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.sidebar, .mobile-menu-toggle')) {
                nav.classList.remove('mobile-menu-open');
            }
        });
        
        // Close menu when clicking on menu items
        const menuItems = nav.querySelectorAll('a');
        menuItems.forEach(item => {
            item.addEventListener('click', () => {
                nav.classList.remove('mobile-menu-open');
            });
        });
    }

    toggleMobileMenu() {
        const nav = document.querySelector('.sidebar, .navigation');
        const toggle = document.querySelector('.mobile-menu-toggle');
        
        if (nav) {
            nav.classList.toggle('mobile-menu-open');
            toggle.classList.toggle('active');
        }
    }

    optimizeCharts() {
        // Optimize TradingView charts for mobile
        const chartContainers = document.querySelectorAll('.tradingview-widget-container, .chart-container');
        chartContainers.forEach(container => {
            container.classList.add('mobile-chart');
            
            if (this.isMobile) {
                // Adjust chart height for mobile
                const chart = container.querySelector('iframe, canvas');
                if (chart) {
                    chart.style.height = '300px';
                }
            }
        });
    }

    setupMobileInteractions() {
        // Setup tap-to-show interactions
        this.setupTapToShow();
        
        // Setup long press interactions
        this.setupLongPress();
        
        // Setup double tap interactions
        this.setupDoubleTap();
    }

    setupTapToShow() {
        const tapElements = document.querySelectorAll('[data-tap-show]');
        tapElements.forEach(element => {
            element.addEventListener('click', (e) => {
                e.preventDefault();
                const target = document.querySelector(element.dataset.tapShow);
                if (target) {
                    target.classList.toggle('show');
                }
            });
        });
    }

    setupLongPress() {
        let pressTimer;
        
        document.addEventListener('touchstart', (e) => {
            const element = e.target.closest('[data-long-press]');
            if (!element) return;
            
            pressTimer = setTimeout(() => {
                this.handleLongPress(element);
            }, 500);
        });
        
        document.addEventListener('touchend', () => {
            clearTimeout(pressTimer);
        });
        
        document.addEventListener('touchmove', () => {
            clearTimeout(pressTimer);
        });
    }

    setupDoubleTap() {
        let lastTap = 0;
        
        document.addEventListener('touchend', (e) => {
            const element = e.target.closest('[data-double-tap]');
            if (!element) return;
            
            const currentTime = new Date().getTime();
            const tapLength = currentTime - lastTap;
            
            if (tapLength < 500 && tapLength > 0) {
                this.handleDoubleTap(element);
            }
            
            lastTap = currentTime;
        });
    }

    setupSwipeGestures() {
        document.addEventListener('touchstart', (e) => {
            this.touchStartX = e.changedTouches[0].screenX;
            this.touchStartY = e.changedTouches[0].screenY;
        }, { passive: true });
        
        document.addEventListener('touchend', (e) => {
            this.touchEndX = e.changedTouches[0].screenX;
            this.touchEndY = e.changedTouches[0].screenY;
            this.handleSwipe(e.target);
        }, { passive: true });
    }

    setupPullToRefresh() {
        if (!this.isMobile) return;
        
        let startY = 0;
        let currentY = 0;
        let pullDistance = 0;
        const threshold = 100;
        
        document.addEventListener('touchstart', (e) => {
            if (window.scrollY === 0) {
                startY = e.touches[0].clientY;
            }
        }, { passive: true });
        
        document.addEventListener('touchmove', (e) => {
            if (window.scrollY === 0 && startY) {
                currentY = e.touches[0].clientY;
                pullDistance = currentY - startY;
                
                if (pullDistance > 0) {
                    this.showPullToRefreshIndicator(pullDistance, threshold);
                }
            }
        }, { passive: true });
        
        document.addEventListener('touchend', () => {
            if (pullDistance > threshold) {
                this.triggerRefresh();
            }
            this.hidePullToRefreshIndicator();
            startY = 0;
            pullDistance = 0;
        }, { passive: true });
    }

    handleTouchStart(e) {
        // Add touch feedback
        const target = e.target.closest('button, .btn, .clickable');
        if (target) {
            target.classList.add('touch-active');
        }
    }

    handleTouchMove(e) {
        // Remove touch feedback when moving
        const activeElements = document.querySelectorAll('.touch-active');
        activeElements.forEach(el => el.classList.remove('touch-active'));
    }

    handleTouchEnd(e) {
        // Remove touch feedback
        setTimeout(() => {
            const activeElements = document.querySelectorAll('.touch-active');
            activeElements.forEach(el => el.classList.remove('touch-active'));
        }, 150);
    }

    handleOrientationChange() {
        setTimeout(() => {
            this.updateOrientation();
            this.adjustLayoutForOrientation();
        }, 100);
    }

    updateOrientation() {
        const orientation = window.innerHeight > window.innerWidth ? 'portrait' : 'landscape';
        
        if (this.orientation !== orientation) {
            this.orientation = orientation;
            document.body.classList.remove('orientation-portrait', 'orientation-landscape');
            document.body.classList.add(`orientation-${orientation}`);
            
            // Trigger custom event
            window.dispatchEvent(new CustomEvent('orientationChanged', {
                detail: { orientation }
            }));
        }
    }

    adjustLayoutForOrientation() {
        if (this.isMobile) {
            // Adjust charts for orientation
            this.adjustChartsForOrientation();
            
            // Adjust tables for orientation
            this.adjustTablesForOrientation();
            
            // Adjust forms for orientation
            this.adjustFormsForOrientation();
        }
    }

    adjustChartsForOrientation() {
        const charts = document.querySelectorAll('.chart-container');
        charts.forEach(chart => {
            if (this.orientation === 'landscape') {
                chart.style.height = '250px';
            } else {
                chart.style.height = '200px';
            }
        });
    }

    adjustTablesForOrientation() {
        const tables = document.querySelectorAll('.table-responsive');
        tables.forEach(table => {
            if (this.orientation === 'landscape') {
                table.classList.add('landscape-mode');
            } else {
                table.classList.remove('landscape-mode');
            }
        });
    }

    adjustFormsForOrientation() {
        const forms = document.querySelectorAll('form');
        forms.forEach(form => {
            if (this.orientation === 'landscape') {
                form.classList.add('landscape-form');
            } else {
                form.classList.remove('landscape-form');
            }
        });
    }

    handleResize() {
        this.detectDevice();
        this.updateOrientation();
        
        // Recalculate layouts
        this.recalculateLayouts();
        
        // Update charts
        this.updateChartsSize();
    }

    recalculateLayouts() {
        // Trigger layout recalculation
        window.dispatchEvent(new CustomEvent('layoutRecalculate'));
    }

    updateChartsSize() {
        // Update chart sizes
        window.dispatchEvent(new CustomEvent('chartsResize'));
    }

    handleSwipe(target) {
        const deltaX = this.touchEndX - this.touchStartX;
        const deltaY = this.touchEndY - this.touchStartY;
        const minSwipeDistance = 50;
        
        if (Math.abs(deltaX) > Math.abs(deltaY) && Math.abs(deltaX) > minSwipeDistance) {
            // Horizontal swipe
            if (deltaX > 0) {
                this.handleSwipeRight(target);
            } else {
                this.handleSwipeLeft(target);
            }
        } else if (Math.abs(deltaY) > minSwipeDistance) {
            // Vertical swipe
            if (deltaY > 0) {
                this.handleSwipeDown(target);
            } else {
                this.handleSwipeUp(target);
            }
        }
    }

    handleSwipeLeft(target) {
        const swipeElement = target.closest('[data-swipe-left]');
        if (swipeElement) {
            const action = swipeElement.dataset.swipeLeft;
            this.executeSwipeAction(action, swipeElement);
        }
    }

    handleSwipeRight(target) {
        const swipeElement = target.closest('[data-swipe-right]');
        if (swipeElement) {
            const action = swipeElement.dataset.swipeRight;
            this.executeSwipeAction(action, swipeElement);
        }
        
        // Default: open mobile menu
        if (this.isMobile && this.touchStartX < 50) {
            this.toggleMobileMenu();
        }
    }

    handleSwipeUp(target) {
        const swipeElement = target.closest('[data-swipe-up]');
        if (swipeElement) {
            const action = swipeElement.dataset.swipeUp;
            this.executeSwipeAction(action, swipeElement);
        }
    }

    handleSwipeDown(target) {
        const swipeElement = target.closest('[data-swipe-down]');
        if (swipeElement) {
            const action = swipeElement.dataset.swipeDown;
            this.executeSwipeAction(action, swipeElement);
        }
    }

    executeSwipeAction(action, element) {
        switch (action) {
            case 'delete':
                this.handleSwipeDelete(element);
                break;
            case 'archive':
                this.handleSwipeArchive(element);
                break;
            case 'next':
                this.handleSwipeNext(element);
                break;
            case 'prev':
                this.handleSwipePrev(element);
                break;
            default:
                // Custom action
                element.dispatchEvent(new CustomEvent('swipe', {
                    detail: { action, element }
                }));
        }
    }

    handleLongPress(element) {
        const action = element.dataset.longPress;
        
        // Add haptic feedback if available
        if (navigator.vibrate) {
            navigator.vibrate(50);
        }
        
        element.dispatchEvent(new CustomEvent('longpress', {
            detail: { action, element }
        }));
    }

    handleDoubleTap(element) {
        const action = element.dataset.doubleTap;
        
        element.dispatchEvent(new CustomEvent('doubletap', {
            detail: { action, element }
        }));
    }

    showPullToRefreshIndicator(distance, threshold) {
        let indicator = document.querySelector('.pull-to-refresh-indicator');
        
        if (!indicator) {
            indicator = document.createElement('div');
            indicator.className = 'pull-to-refresh-indicator';
            indicator.innerHTML = '<div class="spinner"></div><span>Pociągnij aby odświeżyć</span>';
            document.body.insertBefore(indicator, document.body.firstChild);
        }
        
        const progress = Math.min(distance / threshold, 1);
        indicator.style.transform = `translateY(${distance * 0.5}px)`;
        indicator.style.opacity = progress;
        
        if (distance > threshold) {
            indicator.classList.add('ready');
            indicator.querySelector('span').textContent = 'Puść aby odświeżyć';
        } else {
            indicator.classList.remove('ready');
            indicator.querySelector('span').textContent = 'Pociągnij aby odświeżyć';
        }
    }

    hidePullToRefreshIndicator() {
        const indicator = document.querySelector('.pull-to-refresh-indicator');
        if (indicator) {
            indicator.style.transform = 'translateY(-100%)';
            indicator.style.opacity = '0';
            
            setTimeout(() => {
                indicator.remove();
            }, 300);
        }
    }

    triggerRefresh() {
        // Trigger page refresh or custom refresh action
        window.dispatchEvent(new CustomEvent('pullToRefresh'));
        
        // Default: reload page
        setTimeout(() => {
            window.location.reload();
        }, 500);
    }

    preventZoomOnFocus(e) {
        const input = e.target;
        const originalSize = input.style.fontSize;
        input.style.fontSize = '16px';
        input.dataset.originalFontSize = originalSize;
    }

    restoreZoomOnBlur(e) {
        const input = e.target;
        const originalSize = input.dataset.originalFontSize;
        if (originalSize) {
            input.style.fontSize = originalSize;
            delete input.dataset.originalFontSize;
        } else {
            input.style.fontSize = '';
        }
    }

    // Public methods for external use
    isMobileDevice() {
        return this.isMobile;
    }

    isTabletDevice() {
        return this.isTablet;
    }

    getCurrentOrientation() {
        return this.orientation;
    }

    enableMobileMode() {
        document.body.classList.add('force-mobile');
        this.isMobile = true;
        this.optimizeForMobile();
    }

    disableMobileMode() {
        document.body.classList.remove('force-mobile');
        this.detectDevice();
    }
}

// Initialize mobile optimization when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.mobileOptimization = new MobileOptimization();
});

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = MobileOptimization;
}