<template>
  <a-layout
    class="app-shell"
    :class="{
      'app-shell--sidebar-collapsed': sidebarCollapsed,
      'app-shell--presentation': presentationMode
    }"
  >
    <a-layout-sider
      class="app-shell__sidebar"
      :class="{ 'app-shell__sidebar--collapsed': sidebarCollapsed }"
      breakpoint="lg"
      :collapsed="sidebarCollapsed || presentationMode"
      :collapsed-width="72"
      width="248"
    >
      <div class="brand">
        <span class="brand__mark" aria-hidden="true">
          <ShieldCheck :size="22" />
        </span>
        <span>
          <strong>TTCS</strong>
          <small>Evidence cockpit</small>
        </span>
      </div>
      <button
        class="sidebar-toggle"
        type="button"
        :aria-label="sidebarCollapsed ? '展开侧边栏' : '收起侧边栏'"
        @click="sidebarCollapsed = !sidebarCollapsed"
      >
        <PanelLeftClose v-if="!sidebarCollapsed" :size="18" aria-hidden="true" />
        <PanelLeftOpen v-else :size="18" aria-hidden="true" />
      </button>
      <section class="sidebar-signal" aria-label="系统协作状态">
        <span class="signal-pulse" aria-hidden="true" />
        <div>
          <strong>{{ notificationStore.unreadCount || "Live" }}</strong>
          <p>{{ notificationStore.unreadCount ? "条未读协作动态" : "验收链路待命" }}</p>
        </div>
      </section>
      <nav class="nav-list" aria-label="主导航">
        <RouterLink class="nav-item" active-class="nav-item--active" to="/app">
          <LayoutDashboard :size="18" aria-hidden="true" />
          <span>团队与项目</span>
        </RouterLink>
        <RouterLink class="nav-item" active-class="nav-item--active" to="/workbench">
          <ListChecks :size="18" aria-hidden="true" />
          <span>工作台</span>
        </RouterLink>
        <RouterLink class="nav-item" active-class="nav-item--active" to="/notifications">
          <Bell :size="18" aria-hidden="true" />
          <span>通知</span>
          <span v-if="notificationStore.unreadCount" class="nav-badge">{{ notificationStore.unreadCount }}</span>
        </RouterLink>
        <RouterLink
          v-if="teamMembersTarget"
          class="nav-item"
          active-class="nav-item--active"
          :to="teamMembersTarget"
        >
          <UsersRound :size="18" aria-hidden="true" />
          <span>团队成员</span>
        </RouterLink>
        <div v-else class="nav-item nav-item--disabled" aria-disabled="true">
          <UsersRound :size="18" aria-hidden="true" />
          <span>团队成员</span>
        </div>
        <RouterLink v-if="boardTarget" class="nav-item" active-class="nav-item--active" :to="boardTarget">
          <FolderKanban :size="18" aria-hidden="true" />
          <span>项目详情</span>
        </RouterLink>
        <div v-else class="nav-item nav-item--disabled" aria-disabled="true">
          <FolderKanban :size="18" aria-hidden="true" />
          <span>项目详情</span>
        </div>
        <RouterLink v-if="reportTarget" class="nav-item" active-class="nav-item--active" :to="reportTarget">
          <ChartNoAxesColumnIncreasing :size="18" aria-hidden="true" />
          <span>项目报表</span>
        </RouterLink>
        <div v-else class="nav-item nav-item--disabled" aria-disabled="true">
          <ChartNoAxesColumnIncreasing :size="18" aria-hidden="true" />
          <span>项目报表</span>
        </div>
      </nav>

      <section v-if="sidebarMembers.length" class="sidebar-presence" aria-label="团队成员状态">
        <div class="sidebar-presence__heading">
          <span>团队成员</span>
          <strong>{{ sidebarMembers.length }}</strong>
        </div>
        <RouterLink
          v-for="member in sidebarMembers"
          :key="member.id"
          class="presence-item"
          :to="{ name: 'team-member-detail', params: { teamId: member.team_id, memberId: member.user.id } }"
        >
          <span class="presence-dot" aria-hidden="true" />
          <span>{{ member.user.display_name || member.user.email }}</span>
        </RouterLink>
      </section>
    </a-layout-sider>

    <a-layout>
      <a-layout-header class="app-shell__header">
        <button
          class="shell-toggle"
          type="button"
          :aria-label="sidebarCollapsed ? '展开侧边栏' : '收起侧边栏'"
          @click="sidebarCollapsed = !sidebarCollapsed"
        >
          <PanelLeftOpen v-if="sidebarCollapsed" :size="18" aria-hidden="true" />
          <PanelLeftClose v-else :size="18" aria-hidden="true" />
        </button>
        <div class="header-title">
          <span>{{ routeKicker }}</span>
          <strong>{{ routeTitle }}</strong>
        </div>
        <div class="user-area">
          <button
            class="presentation-button"
            type="button"
            :aria-label="presentationMode ? '退出展示模式' : '进入展示模式'"
            @click="presentationMode = !presentationMode"
          >
            <Minimize2 v-if="presentationMode" :size="18" aria-hidden="true" />
            <Maximize2 v-else :size="18" aria-hidden="true" />
          </button>
          <div class="user-chip" aria-label="当前用户">
            <CircleUserRound :size="18" aria-hidden="true" />
            <span>{{ userLabel }}</span>
          </div>
          <a-button danger class="logout-button" :icon="h(LogOut, { size: 16 })" @click="handleLogout">
            退出登录
          </a-button>
        </div>
      </a-layout-header>
      <a-layout-content class="app-shell__content">
        <slot />
      </a-layout-content>
    </a-layout>
  </a-layout>
</template>

<script setup lang="ts">
import {
  Bell,
  ChartNoAxesColumnIncreasing,
  CircleUserRound,
  FolderKanban,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Maximize2,
  Minimize2,
  PanelLeftClose,
  PanelLeftOpen,
  ShieldCheck,
  UsersRound
} from "lucide-vue-next";
import { computed, h, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { useAuthStore } from "../stores/auth";
import { useNotificationStore } from "../stores/notification";
import { useProjectStore } from "../stores/project";
import { useTeamStore } from "../stores/team";

const auth = useAuthStore();
const notificationStore = useNotificationStore();
const teamStore = useTeamStore();
const projectStore = useProjectStore();
const router = useRouter();
const route = useRoute();
const sidebarCollapsed = ref(route.name === "team-project-start");
const presentationMode = ref(false);
const userLabel = computed(() => auth.user?.display_name || auth.user?.email || "未登录");
const teamMembersTarget = computed(() =>
  teamStore.selectedTeamId ? { name: "team-members", params: { teamId: teamStore.selectedTeamId } } : null
);
const boardTarget = computed(() => {
  const projectId = currentProjectId.value;
  return projectId ? { name: "project-detail", params: { projectId } } : null;
});
const reportTarget = computed(() => {
  const projectId = currentProjectId.value;
  return projectId ? { name: "project-reports", params: { projectId } } : null;
});
const currentProjectId = computed(() => {
  const routeProjectId = Number(route.params.projectId);
  if (Number.isFinite(routeProjectId) && routeProjectId > 0) {
    return routeProjectId;
  }
  return projectStore.activeBoard?.project.id ?? projectStore.activeProject?.id ?? null;
});
const routeTitle = computed(() => {
  const names: Record<string, string> = {
    app: "团队作战室",
    "team-project-start": "团队作战室",
    workbench: "我的推进中心",
    notifications: "协作动态",
    "project-reports": "项目可视报表",
    "team-member-detail": "成员主页",
    "project-detail": "项目详情",
    "project-board": "任务看板",
    "team-members": "团队成员"
  };
  const key = typeof route.name === "string" ? route.name : "";
  return names[key] || "任务可追溯协作系统";
});
const routeKicker = computed(() => {
  if (route.name === "notifications") {
    return "ACTIVITY";
  }
  if (route.name === "workbench") {
    return "WORKBENCH";
  }
  if (route.name === "project-reports") {
    return "REPORTING";
  }
  if (route.name === "team-project-start") {
    return "WAR ROOM";
  }
  return "OPERATIONS";
});
const sidebarMembers = computed(() => {
  const teamId = teamStore.selectedTeamId;
  return teamId ? (teamStore.membersByTeam[teamId] ?? []).slice(0, 5) : [];
});

function handleLogout() {
  auth.logout();
  router.push({ name: "login" });
}

onMounted(() => {
  void notificationStore.loadUnreadCount();
});
</script>

<style scoped>
.app-shell {
  min-height: 100dvh;
  background: transparent;
}

.app-shell__sidebar {
  position: relative;
  overflow: hidden;
  background:
    linear-gradient(180deg, rgba(32, 38, 43, 0.94), rgba(32, 38, 43, 0.88)),
    url("https://picsum.photos/seed/ttcs-operations-room/760/1200") center/cover !important;
  box-shadow: 18px 0 60px rgba(32, 38, 43, 0.18);
}

.app-shell__sidebar--collapsed {
  box-shadow: 10px 0 42px rgba(32, 38, 43, 0.12);
}

.app-shell--presentation .app-shell__sidebar {
  display: none;
}

.app-shell__sidebar::after {
  content: "";
  position: absolute;
  inset: auto 18px 18px 18px;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(255, 254, 250, 0.42), transparent);
}

.brand {
  min-height: 68px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 18px;
  color: var(--color-surface);
}

.brand__mark {
  width: 42px;
  height: 42px;
  display: grid;
  place-items: center;
  border: 1px solid rgba(255, 254, 250, 0.18);
  border-radius: 14px;
  background: rgba(255, 254, 250, 0.1);
  box-shadow: var(--shadow-inset);
}

.brand strong,
.brand small {
  display: block;
}

.brand strong {
  font-size: 21px;
  line-height: 1;
}

.brand small {
  margin-top: 4px;
  color: rgba(255, 254, 250, 0.58);
  font-size: 11px;
  letter-spacing: 0;
  text-transform: uppercase;
}

.sidebar-toggle {
  position: absolute;
  top: 76px;
  right: 12px;
  z-index: 2;
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  border: 1px solid rgba(255, 254, 250, 0.16);
  border-radius: 14px;
  color: rgba(255, 254, 250, 0.78);
  background: rgba(255, 254, 250, 0.1);
  box-shadow: var(--shadow-inset);
  cursor: pointer;
}

.sidebar-toggle:hover {
  color: var(--color-surface);
  background: rgba(255, 254, 250, 0.16);
}

.app-shell__sidebar--collapsed .brand {
  justify-content: center;
  padding: 0;
}

.app-shell__sidebar--collapsed .brand > span:last-child,
.app-shell__sidebar--collapsed .sidebar-signal div,
.app-shell__sidebar--collapsed .nav-item span:not(.nav-badge),
.app-shell__sidebar--collapsed .nav-badge,
.app-shell__sidebar--collapsed .sidebar-presence {
  display: none;
}

.app-shell__sidebar--collapsed .sidebar-toggle {
  position: static;
  margin: 6px auto 10px;
}

.app-shell__sidebar--collapsed .sidebar-signal {
  grid-template-columns: 1fr;
  justify-items: center;
  margin: 8px 12px;
  padding: 12px 0;
}

.app-shell__sidebar--collapsed .nav-list {
  align-items: center;
  padding: 12px 8px;
}

.app-shell__sidebar--collapsed .nav-item {
  width: 48px;
  justify-content: center;
  padding: 0;
}

.sidebar-signal {
  display: grid;
  grid-template-columns: 16px 1fr;
  gap: 10px;
  align-items: center;
  margin: 10px 12px 8px;
  padding: 14px;
  border: 1px solid rgba(255, 254, 250, 0.13);
  border-radius: 18px;
  color: rgba(255, 254, 250, 0.72);
  background: rgba(255, 254, 250, 0.08);
  box-shadow: var(--shadow-inset);
}

.sidebar-signal strong {
  display: block;
  color: var(--color-surface);
  font-size: 18px;
  font-variant-numeric: tabular-nums;
}

.sidebar-signal p {
  margin: 2px 0 0;
  font-size: 12px;
}

.signal-pulse {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--color-accent);
  box-shadow: 0 0 0 0 rgba(185, 175, 163, 0.45);
  animation: pulse-signal 2.4s cubic-bezier(0.16, 1, 0.3, 1) infinite;
}

.nav-list {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding: 12px;
}

.nav-item {
  min-height: 44px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 12px;
  border: 1px solid transparent;
  border-radius: 16px;
  color: rgba(255, 254, 250, 0.72);
  text-decoration: none;
  transition:
    transform 180ms cubic-bezier(0.16, 1, 0.3, 1),
    background 180ms cubic-bezier(0.16, 1, 0.3, 1),
    border-color 180ms cubic-bezier(0.16, 1, 0.3, 1);
}

.nav-item:hover {
  transform: translateX(3px);
  border-color: rgba(255, 254, 250, 0.13);
  background: rgba(255, 254, 250, 0.08);
  color: var(--color-surface);
}

.nav-item:active {
  transform: translateX(3px) scale(0.99);
}

.nav-badge {
  min-width: 24px;
  margin-left: auto;
  padding: 2px 7px;
  border-radius: 999px;
  text-align: center;
  font-size: 12px;
  font-weight: 700;
  background: var(--color-danger);
  color: #ffffff;
}

.nav-item--active {
  border-color: rgba(255, 254, 250, 0.2);
  background: rgba(255, 254, 250, 0.14);
  color: var(--color-surface);
  box-shadow: var(--shadow-inset);
}

.nav-item--disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.sidebar-presence {
  display: grid;
  gap: 8px;
  margin: 18px 12px 12px;
  padding: 14px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 18px;
  color: rgba(255, 255, 255, 0.78);
  background: rgba(255, 254, 250, 0.07);
  box-shadow: var(--shadow-inset);
}

.sidebar-presence__heading,
.presence-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.sidebar-presence__heading {
  justify-content: space-between;
  font-size: 12px;
  font-weight: 750;
}

.presence-item {
  min-height: 38px;
  padding: 0 8px;
  border-radius: 12px;
  color: rgba(255, 255, 255, 0.82);
  text-decoration: none;
  font-size: 13px;
}

.presence-item:hover {
  background: rgba(255, 254, 250, 0.08);
  color: var(--color-surface);
}

.presence-dot {
  width: 9px;
  height: 9px;
  flex: 0 0 auto;
  border-radius: 50%;
  background: var(--color-accent);
}

.app-shell__header {
  height: auto;
  min-height: 58px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin: 14px 18px 0;
  padding: 8px 12px;
  border: 1px solid color-mix(in srgb, var(--color-border) 82%, transparent);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.48);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.92),
    0 22px 70px -58px rgba(32, 38, 43, 0.44);
  backdrop-filter: blur(24px) saturate(1.08);
  line-height: 1.4;
}

.shell-toggle {
  width: 42px;
  height: 42px;
  flex: 0 0 auto;
  display: grid;
  place-items: center;
  border: 1px solid var(--color-border);
  border-radius: 16px;
  color: var(--color-text-muted);
  background: rgba(255, 255, 255, 0.58);
  box-shadow: var(--shadow-inset);
  cursor: pointer;
}

.presentation-button {
  width: 42px;
  height: 42px;
  flex: 0 0 auto;
  display: grid;
  place-items: center;
  border: 1px solid var(--color-border);
  border-radius: 16px;
  color: var(--color-text-muted);
  background: rgba(255, 255, 255, 0.58);
  box-shadow: var(--shadow-inset);
  cursor: pointer;
}

.presentation-button:hover {
  color: var(--color-primary-strong);
  border-color: color-mix(in srgb, var(--color-primary) 38%, var(--color-border));
}

.app-shell--presentation .app-shell__header {
  position: fixed;
  top: 16px;
  right: 18px;
  z-index: 20;
  width: auto;
  min-height: 0;
  margin: 0;
  padding: 8px;
  border-radius: 999px;
}

.app-shell--presentation .shell-toggle,
.app-shell--presentation .header-title,
.app-shell--presentation .user-chip,
.app-shell--presentation .logout-button {
  display: none;
}

.app-shell--presentation .user-area {
  gap: 0;
}

.app-shell--presentation .app-shell__content {
  padding: 22px 28px 32px;
}

.shell-toggle:hover {
  color: var(--color-primary-strong);
  border-color: color-mix(in srgb, var(--color-primary) 38%, var(--color-border));
}

.header-title {
  flex: 1;
  color: var(--color-text);
}

.header-title span,
.header-title strong {
  display: block;
}

.header-title span {
  color: var(--color-text-muted);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.header-title strong {
  margin-top: 2px;
  font-size: 18px;
  font-weight: 850;
}

.user-area {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.user-chip {
  min-height: 42px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 12px;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  color: var(--color-text-muted);
  background: var(--color-surface-raised);
  box-shadow: var(--shadow-inset);
}

.logout-button {
  min-height: 42px;
}

.app-shell__content {
  padding: 22px 24px 28px;
}

@media (max-width: 767px) {
  .app-shell__header {
    margin: 10px 10px 0;
    align-items: flex-start;
    padding: 12px 16px;
  }

  .app-shell__content {
    padding: 14px 12px 22px;
  }
}

@keyframes pulse-signal {
  0% {
    box-shadow: 0 0 0 0 rgba(185, 175, 163, 0.42);
  }
  70% {
    box-shadow: 0 0 0 12px rgba(185, 175, 163, 0);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(185, 175, 163, 0);
  }
}
</style>
