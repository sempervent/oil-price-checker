<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useApi } from "../composables/useApi";

const api = useApi();
const pending = ref<{ id: number; email: string; full_name: string | null }[]>([]);

async function refresh() {
  pending.value = await api.get("/admin/users/pending");
}

async function approve(id: number) {
  await api.post(`/admin/users/${id}/approve`, {});
  await refresh();
}

async function reject(id: number) {
  await api.post(`/admin/users/${id}/reject`, {});
  await refresh();
}

onMounted(refresh);
</script>

<template>
  <div class="card">
    <h2>Pending approvals</h2>
    <table>
      <thead>
        <tr>
          <th>Email</th>
          <th>Name</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="u in pending" :key="u.id">
          <td>{{ u.email }}</td>
          <td>{{ u.full_name }}</td>
          <td>
            <button type="button" @click="approve(u.id)">Approve</button>
            <button type="button" style="margin-left: 0.35rem" @click="reject(u.id)">Reject</button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
