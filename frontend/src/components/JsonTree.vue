<script setup lang="ts">
interface JsonProps {
  data: unknown
  depth?: number
}

const props = withDefaults(defineProps<JsonProps>(), {
  depth: 0,
})

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value)

const isArray = (value: unknown): value is unknown[] => Array.isArray(value)

const isPrimitive = (value: unknown): boolean =>
  value === null || ['string', 'number', 'boolean'].includes(typeof value)
</script>

<template>
  <div class="json-tree">
    <template v-if="isObject(props.data)">
      <div v-for="(value, key) in props.data" :key="String(key)" class="json-row" :style="{ paddingLeft: `${props.depth * 12}px` }">
        <div class="json-key">{{ key }}</div>
        <div v-if="isPrimitive(value)" class="json-value primitive">{{ value }}</div>
        <JsonTree v-else :data="value" :depth="props.depth + 1" />
      </div>
    </template>

    <template v-else-if="isArray(props.data)">
      <div v-for="(item, idx) in props.data" :key="idx" class="json-row" :style="{ paddingLeft: `${props.depth * 12}px` }">
        <div class="json-key">#{{ idx + 1 }}</div>
        <div v-if="isPrimitive(item)" class="json-value primitive">{{ item }}</div>
        <JsonTree v-else :data="item" :depth="props.depth + 1" />
      </div>
    </template>

    <template v-else>
      <div class="json-value primitive">{{ props.data }}</div>
    </template>
  </div>
</template>
