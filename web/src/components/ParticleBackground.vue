<script setup>
const particles = Array.from({ length: 36 }, (_, i) => ({
  id: i,
  size: 8 + (i % 7) * 4,
  left: (i * 17 + 9) % 100,
  delay: (i % 9) * 0.55,
  duration: 10 + (i % 6) * 2,
  drift: (i % 2 === 0 ? 1 : -1) * (8 + (i % 5) * 4),
  opacity: 0.16 + (i % 5) * 0.06,
  color: i % 3 === 0 ? "orange" : "blue",
}));
</script>

<template>
  <div class="global-particle-layer" aria-hidden="true">
    <span
      v-for="p in particles"
      :key="p.id"
      class="global-particle"
      :style="{
        '--size': `${p.size}px`,
        '--left': `${p.left}%`,
        '--delay': `${p.delay}s`,
        '--duration': `${p.duration}s`,
        '--drift': `${p.drift}px`,
        '--opacity': p.opacity,
        '--mid': p.color === 'blue' ? 'var(--particle-blue)' : 'var(--particle-orange)',
        '--glow': p.color === 'blue' ? 'var(--particle-blue-glow)' : 'var(--particle-orange-glow)',
      }"
    />
  </div>
</template>

<style scoped>
.global-particle-layer {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
  overflow: hidden;
}

.global-particle {
  position: absolute;
  left: var(--left);
  bottom: -12%;
  width: var(--size);
  height: var(--size);
  border-radius: 50%;
  background: radial-gradient(circle at 30% 30%, #ffffff 0%, var(--mid) 52%, transparent 100%);
  opacity: var(--opacity);
  filter: blur(0.1px);
  box-shadow: 0 0 12px var(--glow);
  animation: global-particle-float var(--duration) ease-in-out var(--delay) infinite;
}

@keyframes global-particle-float {
  0% {
    transform: translateX(0) translateY(0) scale(0.9);
  }
  30% {
    transform: translateX(var(--drift)) translateY(-30vh) scale(1.03);
  }
  55% {
    transform: translateX(calc(var(--drift) * -0.6)) translateY(-56vh) scale(0.95);
  }
  100% {
    transform: translateX(calc(var(--drift) * 0.4)) translateY(-112vh) scale(1.04);
  }
}

@media (prefers-reduced-motion: reduce) {
  .global-particle {
    animation: none;
  }
}
</style>
