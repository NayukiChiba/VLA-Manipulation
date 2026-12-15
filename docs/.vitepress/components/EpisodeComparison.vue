<script setup>
import { onMounted, ref } from 'vue'
import data from '../../project/figures/spatial-task0.json'
import first from '../../project/figures/spatial-i1.mp4'
import second from '../../project/figures/spatial-i2.mp4'

const clips = [first, second].map((src, index) => ({ src, ...data.rows[index] }))
const players = []
const target = ref(0)
const positions = ref([0, 0])
const playing = ref([false, false])
const interactive = ref(false)
const fps = 20

onMounted(() => {
  interactive.value = true
  clips.forEach((_, i) => align(i))
})

function toggle(index) {
  const player = players[index]
  if (!player.paused) return player.pause()
  if (player.ended) player.currentTime = 0
  player.play().catch(() => { player.controls = true })
}

function align(index) {
  const player = players[index]
  if (!player || !player.readyState) return
  player.pause()
  // 选中帧的显示区间中点，避免在边界上落入前一帧。
  player.currentTime = (Math.min(target.value, clips[index].steps) + 0.5) / fps
}

function seek(step) {
  target.value = step
  clips.forEach((_, index) => align(index))
}

function readPosition(index, player) {
  positions.value[index] = Math.min(clips[index].steps, Math.floor(player.currentTime * fps))
}
</script>

<template>
  <section aria-label="两次抓取的原始视频" class="comparison">
    <div class="clips">
      <div v-for="(clip, i) in clips" :key="clip.key">
        <div class="label">
          <strong>初态 {{ clip.initial_state }}</strong>
          <span>{{ clip.success ? '成功' : '超时' }} · {{ clip.steps }} 步</span>
        </div>
        <video
          :ref="el => players[i] = el"
          :src="clip.src" :controls="!interactive" muted playsinline preload="metadata"
          :aria-label="'初态 ' + clip.initial_state + ' 的双视角回放'"
          @loadedmetadata="align(i)" @seeked="readPosition(i, $event.target)"
          @play="playing[i] = true" @pause="playing[i] = false"
          @timeupdate="readPosition(i, $event.target)"
        />
        <div class="frame">
          第 {{ positions[i] }} 帧 · {{ (positions[i] / fps).toFixed(2) }} 秒
          <span v-if="positions[i] === clip.steps"> · 末帧</span>
        </div>
        <div class="actions">
          <button v-if="interactive" type="button" @click="toggle(i)">
            {{ playing[i] ? '暂停' : '播放' }}初态 {{ clip.initial_state }}
          </button>
          <a :href="clip.src" target="_blank" rel="noopener">查看原视频 ↗</a>
        </div>
      </div>
    </div>
    <label for="episode-step">按控制步定位两段回放</label>
    <input id="episode-step" type="range" min="0" :max="clips[1].steps"
      :value="target" @input="seek(Number($event.target.value))" />
    <div class="presets">
      <button v-for="step in [0, 38, 42, 83, 95, 280]" :key="step"
        type="button" :aria-label="'定位到第 ' + step + ' 步'" @click="seek(step)">
        {{ step === 0 ? '初始画面' : '第 ' + step + ' 步' }}
      </button>
    </div>
    <p>拖动滑块或点步号同时定位。任一回合结束后停在末帧。各自的播放键可单独看完整回放。</p>
  </section>
</template>

<style scoped>
.comparison {
  padding: 16px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  font-size: 14px;
}
.clips { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.label { display: flex; justify-content: space-between; margin-bottom: 6px; }
video { display: block; width: 100%; aspect-ratio: 2; background: #101216; border-radius: 6px; }
.frame { font-variant-numeric: tabular-nums; margin: 4px 0; }
.actions { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
input { display: block; width: 100%; accent-color: var(--vp-c-brand-1); margin: 10px 0 12px; }
.presets { display: flex; flex-wrap: wrap; gap: 6px; }
button { background: var(--vp-c-default-soft); padding: 4px 10px; border-radius: 5px; }
button:hover, button:focus-visible { color: var(--vp-c-brand-1); outline: 1px solid currentColor; }
p { margin: 12px 0 0; color: var(--vp-c-text-2); line-height: 1.6; }
@media (max-width: 639px) {
  .clips { grid-template-columns: 1fr; gap: 4px; }
}
</style>
