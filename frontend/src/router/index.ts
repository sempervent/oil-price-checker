import { createRouter, createWebHistory } from "vue-router";
import { useSessionStore } from "../stores/session";

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: "/login", component: () => import("../views/LoginView.vue") },
    { path: "/signup", component: () => import("../views/SignupView.vue") },
    {
      path: "/",
      component: () => import("../views/DashboardView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/trends",
      component: () => import("../views/TrendsView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/states/:postal",
      component: () => import("../views/StateDetailView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/alerts",
      component: () => import("../views/AlertsView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/admin",
      component: () => import("../views/AdminQueueView.vue"),
      meta: { requiresAuth: true, requiresAdmin: true },
    },
    {
      path: "/ops",
      component: () => import("../views/OpsView.vue"),
      meta: { requiresAuth: true, requiresAdmin: true },
    },
  ],
});

router.beforeEach(async (to) => {
  const session = useSessionStore();
  if (!session.token) {
    await session.trySilentRefresh();
  }
  if (session.token && !session.user) {
    try {
      await session.loadMe();
    } catch {
      await session.logout();
    }
  }
  if (to.meta.requiresAuth && !session.token) {
    return { path: "/login", query: { redirect: to.fullPath } };
  }
  if (to.meta.requiresAdmin && session.user?.role !== "admin") {
    return { path: "/" };
  }
  return true;
});

export default router;
