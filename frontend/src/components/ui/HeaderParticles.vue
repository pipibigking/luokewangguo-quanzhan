<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'

const canvasRef = ref<HTMLCanvasElement | null>(null)
let animationId = 0

interface Particle {
    x: number
    y: number
    vx: number
    vy: number
    size: number
    baseAngle: number
    orbitRadius: number
    orbitSpeed: number
    spin: number
    imgIndex: number
}

const ballImages = [
    '/images/balls/暗星球.png',
    '/images/balls/变幻球.png',
    '/images/balls/捕光球.png',
    '/images/balls/调温球.png',
    '/images/balls/光合球.png',
    '/images/balls/国王球.png',
    '/images/balls/好战球.png',
    '/images/balls/绝缘球.png',
    '/images/balls/可可果球.png',
    '/images/balls/美妙球.png',
    '/images/balls/淘沙球.png',
    '/images/balls/网兜球.png',
    '/images/balls/织梦棱镜球.png'
]

function initParticles() {
    const canvas = canvasRef.value
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let dpr = 1
    let lastW = 0
    let lastH = 0
    let particles: Particle[] = []

    const syncCanvasSize = () => {
        if (!canvas) return
        dpr = window.devicePixelRatio || 1
        const rect = canvas.getBoundingClientRect()
        const w = Math.round(rect.width)
        const h = Math.round(rect.height)
        if (w === 0 || h === 0) return
        const changed = w !== lastW || h !== lastH
        if (!changed && canvas.width === w * dpr && canvas.height === h * dpr) return
        canvas.width = w * dpr
        canvas.height = h * dpr
        // 尺寸变化时按比例迁移已有粒子，避免聚集在左上角或比例错乱
        if (lastW > 0 && lastH > 0 && particles.length && (w !== lastW || h !== lastH)) {
            const kx = w / lastW
            const ky = h / lastH
            for (const p of particles) {
                p.x *= kx
                p.y *= ky
            }
        }
        lastW = w
        lastH = h
    }

    const getRect = () => {
        if (!canvas) return { w: 0, h: 0 }
        const rect = canvas.getBoundingClientRect()
        return { w: Math.round(rect.width), h: Math.round(rect.height) }
    }

    syncCanvasSize()
    window.addEventListener('resize', syncCanvasSize)

    // 首屏时 header 的尺寸/字体/背景图加载都会改变 canvas 尺寸，
    // 用 ResizeObserver 持续同步，修复精灵球首屏被拉伸变形的问题
    let resizeObserver: ResizeObserver | null = null
    if (typeof ResizeObserver !== 'undefined') {
        resizeObserver = new ResizeObserver(() => syncCanvasSize())
        resizeObserver.observe(canvas)
        if (canvas.parentElement) resizeObserver.observe(canvas.parentElement)
    }
    const rafSync = requestAnimationFrame(() => {
        syncCanvasSize()
        requestAnimationFrame(() => syncCanvasSize())
    })

    const loadedImages: HTMLImageElement[] = []
    let imagesLoaded = 0

    ballImages.forEach((src, index) => {
        const img = new Image()
        img.crossOrigin = 'anonymous'
        img.onload = () => {
            imagesLoaded++
            if (imagesLoaded === ballImages.length) {
                startAnimation()
            }
        }
        img.onerror = () => {
            console.warn(`精灵球图片加载失败: ${src}`)
            imagesLoaded++
            if (imagesLoaded === ballImages.length) {
                startAnimation()
            }
        }
        img.src = src
        loadedImages[index] = img
    })

    function startAnimation() {
        syncCanvasSize()
        const size = getRect()
        const seedW = size.w || window.innerWidth
        const seedH = size.h || 360
        const particleCount = 50
        particles = []

        for (let i = 0; i < particleCount; i++) {
            const angle = Math.random() * Math.PI * 2
            const radius = Math.random() * 0.3 + 0.1

            particles.push({
                x: Math.random() * seedW,
                y: Math.random() * seedH,
                vx: 0,
                vy: 0,
                size: 36,
                baseAngle: angle,
                orbitRadius: radius,
                orbitSpeed: (Math.random() * 0.002 + 0.001) * (Math.random() > 0.5 ? 1 : -1),
                spin: (Math.random() - 0.5) * 0.001,
                imgIndex: Math.floor(Math.random() * 13)
            })
        }

        let mouseX = -9999
        let mouseY = -9999
        let isMouseOverCanvas = false

        const handleMouseMove = (e: MouseEvent) => {
            const rect = canvas?.getBoundingClientRect()
            if (!rect) return

            const x = e.clientX - rect.left
            const y = e.clientY - rect.top

            if (x >= 0 && x <= rect.width && y >= 0 && y <= rect.height) {
                mouseX = x
                mouseY = y
                isMouseOverCanvas = true
            } else {
                isMouseOverCanvas = false
            }
        }

        const handleMouseLeave = () => {
            isMouseOverCanvas = false
        }

        window.addEventListener('mousemove', handleMouseMove)
        canvas?.addEventListener('mouseleave', handleMouseLeave)

        function animate() {
            if (!ctx || !canvas) return

            const size = getRect()
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
            ctx.clearRect(0, 0, size.w, size.h)

            for (const p of particles) {
                p.baseAngle += p.orbitSpeed

                const orbitX = Math.cos(p.baseAngle) * p.orbitRadius
                const orbitY = Math.sin(p.baseAngle) * p.orbitRadius

                p.x += orbitX
                p.y += orbitY

                if (isMouseOverCanvas) {
                    const dx = mouseX - p.x
                    const dy = mouseY - p.y
                    const dist = Math.sqrt(dx * dx + dy * dy)

                    if (dist < 350 && dist > 20) {
                        const force = (350 - dist) / 350
                        const attractionStrength = 0.05
                        p.vx += (dx / dist) * force * attractionStrength
                        p.vy += (dy / dist) * force * attractionStrength
                    }
                }

                p.vx *= 0.95
                p.vy *= 0.95

                p.x += p.vx
                p.y += p.vy

                if (p.x < -p.size) {
                    p.x = size.w + p.size
                    p.baseAngle = Math.random() * Math.PI * 2
                }
                if (p.x > size.w + p.size) {
                    p.x = -p.size
                    p.baseAngle = Math.random() * Math.PI * 2
                }
                if (p.y < -p.size) {
                    p.y = size.h + p.size
                    p.baseAngle = Math.random() * Math.PI * 2
                }
                if (p.y > size.h + p.size) {
                    p.y = -p.size
                    p.baseAngle = Math.random() * Math.PI * 2
                }

                p.baseAngle += p.spin

                const img = loadedImages[p.imgIndex]
                if (img && img.complete && img.naturalWidth > 0) {
                    ctx.save()
                    ctx.globalAlpha = 1.0
                    ctx.translate(p.x, p.y)
                    ctx.rotate(p.baseAngle * 0.1)

                    const drawSize = p.size
                    const srcSize = Math.min(img.naturalWidth, img.naturalHeight)
                    const sx = (img.naturalWidth - srcSize) / 2
                    const sy = (img.naturalHeight - srcSize) / 2

                    ctx.drawImage(
                        img,
                        sx, sy, srcSize, srcSize,
                        -drawSize / 2,
                        -drawSize / 2,
                        drawSize,
                        drawSize
                    )
                    ctx.restore()
                }
            }

            animationId = requestAnimationFrame(animate)
        }

        animate()

        return () => {
            window.removeEventListener('resize', syncCanvasSize)
            window.removeEventListener('mousemove', handleMouseMove)
            canvas?.removeEventListener('mouseleave', handleMouseLeave)
            cancelAnimationFrame(animationId)
        }
    }

    return () => {
        window.removeEventListener('resize', syncCanvasSize)
        cancelAnimationFrame(rafSync)
        if (resizeObserver) resizeObserver.disconnect()
        cancelAnimationFrame(animationId)
    }
}

onMounted(() => {
    const cleanup = initParticles()
    onUnmounted(() => {
        if (cleanup) cleanup()
    })
})
</script>

<template>
    <canvas ref="canvasRef" class="header-particles-canvas"></canvas>
</template>

<style scoped>
.header-particles-canvas {
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    pointer-events: auto;
    z-index: 1;
}
</style>
