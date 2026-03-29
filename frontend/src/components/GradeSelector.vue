<script setup lang="ts">
const model = defineModel<string>({ required: true });
const grades = ["REGULAR", "MIDGRADE", "PREMIUM", "DIESEL", "E85"];
</script>

<template>
  <label>
    Grade
    <select v-model="model">
      <option v-for="g in grades" :key="g" :value="g">{{ g }}</option>
    </select>
  </label>
</template>
