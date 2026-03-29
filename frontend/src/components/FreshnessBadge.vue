<script setup lang="ts">
defineProps<{ label: string; last?: string | null }>();
</script>

<template>
  <span
    style="
      display: inline-block;
      padding: 0.15rem 0.45rem;
      border-radius: 999px;
      font-size: 0.75rem;
      background: rgba(61, 214, 198, 0.15);
      border: 1px solid rgba(61, 214, 198, 0.35);
    "
  >
    {{ label }}<template v-if="last"> · {{ last }}</template>
  </span>
</template>
