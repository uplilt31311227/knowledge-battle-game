/*
 * 手機、平板自動橫向。
 * 1. 直立時第一次點擊，切全螢幕並鎖定橫向（Android Chrome 等支援的瀏覽器）。
 * 2. 鎖不住（iPhone、iPad Safari）且仍是直立時，把整頁轉 90 度顯示。
 * 旋轉時頁面內的「邏輯寬高」與座標要換算，遊戲透過 Landscape.size() 與 Landscape.toLocal() 取得。
 */
(function () {
    const root = document.documentElement;
    const touchOnly = (navigator.maxTouchPoints > 0 || 'ontouchstart' in window)
        && !matchMedia('(any-pointer: fine)').matches;
    const handheld = touchOnly && Math.min(screen.width, screen.height) <= 1100;

    const Landscape = {
        handheld,
        rotated: false,
        // 旋轉後頁面看到的寬高（寬＝實體高）
        size() {
            return this.rotated
                ? { width: innerHeight, height: innerWidth }
                : { width: innerWidth, height: innerHeight };
        },
        // 螢幕座標 → 旋轉後頁面座標（順時針轉 90 度的反函數）
        toLocal(clientX, clientY) {
            return this.rotated ? { x: clientY, y: innerWidth - clientX } : { x: clientX, y: clientY };
        }
    };
    window.Landscape = Landscape;

    // 頁面高度不足（手機橫向）時加上 .short，改用精簡版面
    function markShort() {
        root.classList.toggle('short', Landscape.size().height < 560);
    }
    addEventListener('resize', markShort);
    addEventListener('landscapechange', markShort);
    markShort();
    if (!handheld) return;

    function update() {
        const rotate = innerHeight > innerWidth;
        root.style.setProperty('--lw', `${rotate ? innerHeight : innerWidth}px`);
        root.style.setProperty('--lh', `${rotate ? innerWidth : innerHeight}px`);
        if (rotate !== Landscape.rotated) {
            Landscape.rotated = rotate;
            root.classList.toggle('rotated', rotate);
            dispatchEvent(new Event('landscapechange'));
        }
    }

    async function lock() {
        if (!Landscape.rotated) return;            // 本來就橫向（含教室大屏）不切全螢幕
        removeEventListener('pointerup', lock, true);
        try {
            if (!document.fullscreenElement && root.requestFullscreen) {
                await root.requestFullscreen({ navigationUI: 'hide' });
            }
            await screen.orientation.lock('landscape');
        } catch (e) {
            // 不支援就維持旋轉顯示
        }
    }

    const style = document.createElement('style');
    style.textContent = `
        html.rotated, html.rotated body { overflow: hidden; }
        html.rotated body {
            position: fixed; top: 0; left: 0;
            width: var(--lw); height: var(--lh);
            min-height: 0;
            transform-origin: top left;
            transform: rotate(90deg) translateY(-100%);
            overflow-y: auto;
        }`;
    document.head.appendChild(style);
    addEventListener('resize', update);
    addEventListener('orientationchange', () => setTimeout(update, 200));
    addEventListener('pointerup', lock, true);
    update();
})();
