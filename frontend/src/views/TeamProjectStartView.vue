<template>
  <AppLayout>
    <section class="start-view" :style="heroAtmosphereStyle">
      <header class="page-header image-atmosphere" :style="heroAtmosphereStyle">
        <div class="hero-media-frame" aria-hidden="true">
          <div class="hero-media-frame__glass" />
        </div>
        <div class="hero-copy motion-rise">
          <p class="eyebrow">TEAM OPERATIONS</p>
          <h1>团队作战室</h1>
          <p>用一张协作地图串起团队、成员、项目进度和证据链路，把交付现场从列表里解放出来。</p>
        </div>
        <div class="hero-stack motion-rise" aria-label="验收链路预览">
          <div class="hero-stack__rail" aria-hidden="true" />
          <div class="hero-stack__item">
            <span class="hero-stack__icon">
              <FileCheck2 :size="18" aria-hidden="true" />
            </span>
            <span class="hero-stack__copy">
              <strong>Evidence</strong>
              <small>证据沉淀</small>
            </span>
          </div>
          <div class="hero-stack__item">
            <span class="hero-stack__icon">
              <ShieldCheck :size="18" aria-hidden="true" />
            </span>
            <span class="hero-stack__copy">
              <strong>Review</strong>
              <small>审核把关</small>
            </span>
          </div>
          <div class="hero-stack__item hero-stack__item--accent">
            <span class="hero-stack__icon hero-stack__icon--pulse">
              <Activity :size="18" aria-hidden="true" />
            </span>
            <span class="hero-stack__copy">
              <strong>Delivery</strong>
              <small>交付出口</small>
            </span>
          </div>
        </div>
        <a-button type="primary" class="hero-action" :icon="h(Plus, { size: 16 })" @click="showCreateTeam = true">
          创建团队
        </a-button>
      </header>

      <a-alert v-if="teamStore.error || projectStore.error" type="error" show-icon class="state-alert">
        <template #message>{{ teamStore.error || projectStore.error }}</template>
        <template #description>
          <a-button size="small" @click="refresh">重试</a-button>
        </template>
      </a-alert>

      <a-skeleton v-if="teamStore.loading || projectStore.loading" active :paragraph="{ rows: 5 }" />

      <template v-else>
        <section v-if="teamStore.myInvitations.length" class="panel invitation-panel">
          <div>
            <h2>你有待接受的团队邀请</h2>
            <p>接受后会按邀请角色加入团队。</p>
          </div>
          <ul class="invitation-list">
            <li v-for="invitation in teamStore.myInvitations" :key="invitation.id">
              <span>{{ invitation.email }}</span>
              <a-tag color="blue">{{ roleLabel(invitation.role) }}</a-tag>
              <a-button type="primary" size="small" @click="handleAcceptInvitation(invitation.id)">接受邀请</a-button>
            </li>
          </ul>
        </section>

        <section v-if="!teamStore.hasTeams" class="panel empty-panel">
          <UsersRound :size="32" aria-hidden="true" />
          <h2>还没有团队</h2>
          <p>创建团队后，你可以邀请成员并创建第一个项目看板。</p>
          <a-button type="primary" size="large" :icon="h(Plus, { size: 16 })" @click="showCreateTeam = true">
            创建第一个团队
          </a-button>
        </section>

        <section v-else class="war-room">
          <div class="metric-ribbon" aria-label="团队协作摘要">
            <article v-for="metric in warRoomMetrics" :key="metric.label" class="metric-tile metric-sheen">
              <span>{{ metric.label }}</span>
              <strong>{{ metric.value }}</strong>
              <small>{{ metric.hint }}</small>
            </article>
          </div>

          <div class="command-layout">
          <section class="panel team-panel command-map-panel">
            <div class="section-heading">
              <div>
                <p class="eyebrow">COLLABORATION MAP</p>
                <h2>协作地图</h2>
              </div>
              <span>{{ teamStore.teams.length }} 个团队</span>
            </div>
            <div class="team-switcher" aria-label="团队切换器">
              <article
                v-for="team in teamStore.teams"
                :key="team.id"
                class="team-switcher__item"
                :class="{ 'team-switcher__item--active': team.id === teamStore.selectedTeamId }"
              >
                <button class="team-switcher__button" type="button" @click="selectTeam(team.id)">
                  <span class="team-switcher__mark" aria-hidden="true">{{ team.name.slice(0, 1).toUpperCase() }}</span>
                  <span class="team-switcher__copy">
                    <strong>{{ team.name }}</strong>
                    <small>{{ team.id === teamStore.selectedTeamId ? "当前团队" : "可切换团队" }}</small>
                  </span>
                </button>
                <RouterLink class="team-switcher__link" :to="{ name: 'team-detail', params: { teamId: team.id } }">
                  查看详情
                  <ArrowRight :size="14" aria-hidden="true" />
                </RouterLink>
              </article>
            </div>

            <div v-if="selectedTeam" class="command-map" aria-label="团队、项目、成员和风险的协作地图">
              <div class="map-orbit map-orbit--one" aria-hidden="true" />
              <div class="map-orbit map-orbit--two" aria-hidden="true" />
              <div class="map-node map-node--team">
                <span class="team-mark" aria-hidden="true">{{ selectedTeam.name.slice(0, 1).toUpperCase() }}</span>
                <strong>{{ selectedTeam.name }}</strong>
                <small>{{ selectedTeam.description || "团队交付现场" }}</small>
              </div>
              <button
                v-for="(project, index) in mapProjects"
                :key="project.id"
                class="map-node map-node--project"
                :class="`map-node--project-${index + 1}`"
                type="button"
                @click="focusProject(project.id)"
              >
                <FolderKanban :size="18" aria-hidden="true" />
                <strong>{{ project.name }}</strong>
                <small>{{ projectMemberCount(project.id) }} 名成员 · {{ projectProgress(project.id) }}</small>
              </button>
              <div v-if="visibleProjects.length > mapProjects.length" class="map-node map-node--more">
                <strong>+{{ visibleProjects.length - mapProjects.length }}</strong>
                <small>更多项目</small>
              </div>
              <div class="map-member-cloud" aria-label="成员状态">
                <RouterLink
                  v-for="member in memberPreview"
                  :key="member.id"
                  class="member-avatar member-avatar--map"
                  :title="member.user.display_name || member.user.email"
                  :to="{ name: 'team-member-detail', params: { teamId: member.team_id, memberId: member.user.id } }"
                >
                  {{ memberInitial(member.user.display_name || member.user.email) }}
                </RouterLink>
              </div>
            </div>
            <div v-else class="command-map command-map--empty">
              <UsersRound :size="34" aria-hidden="true" />
              <strong>选择团队后生成协作地图</strong>
              <p>地图会使用真实团队、项目和成员数据，不展示虚构节点。</p>
            </div>
          </section>

          <aside class="side-rail">
          <section class="panel member-panel">
            <div class="section-heading">
              <div>
                <p class="eyebrow">MEMBERS</p>
                <h2>成员状态</h2>
              </div>
              <span>{{ selectedMembers.length }}</span>
            </div>
            <a-empty v-if="selectedMembers.length === 0" description="当前团队还没有成员数据。" />
            <div v-else class="member-strip">
              <RouterLink
                v-for="member in selectedMembers"
                :key="member.id"
                class="member-chip"
                :to="{ name: 'team-member-detail', params: { teamId: member.team_id, memberId: member.user.id } }"
              >
                <span class="member-avatar" aria-hidden="true">{{ memberInitial(member.user.display_name || member.user.email) }}</span>
                <span>
                  <strong>{{ member.user.display_name || member.user.email }}</strong>
                  <small>{{ roleLabel(member.role) }} · {{ derivedMemberStatus(member.user.id) }}</small>
                </span>
              </RouterLink>
            </div>
          </section>

          <section class="evidence-panel">
            <div class="section-heading section-heading--dark">
              <div>
                <p class="eyebrow">EVIDENCE TIMELINE</p>
                <h2>证据链时间线</h2>
              </div>
            </div>
            <div class="evidence-timeline">
              <div v-for="item in evidenceItems" :key="item.title" class="evidence-item">
                <span class="timeline-dot" aria-hidden="true" />
                <div>
                  <strong>{{ item.title }}</strong>
                  <p>{{ item.body }}</p>
                </div>
              </div>
            </div>
            <div class="evidence-visual" aria-hidden="true" />
          </section>
          </aside>
          </div>

          <section class="panel project-panel">
            <div class="section-heading">
              <div>
                <p class="eyebrow">PROJECTS</p>
                <h2>项目进度</h2>
              </div>
              <div class="heading-actions">
                <span>{{ visibleProjects.length }} 个项目</span>
                <a-button size="small" type="primary" :disabled="!teamStore.selectedTeamId" @click="showCreateProject = true">
                  创建项目
                </a-button>
              </div>
            </div>
            <a-empty v-if="visibleProjects.length === 0" description="当前团队还没有项目。" />
            <div v-else class="project-card-grid">
              <article v-for="project in visibleProjects" :key="project.id" class="project-card">
                <div class="project-card__main">
                  <FolderKanban :size="20" aria-hidden="true" />
                  <div>
                    <h3>{{ project.name }}</h3>
                    <p>{{ project.description || "暂无项目说明" }}</p>
                  </div>
                </div>
                <div class="progress-visual" aria-label="项目进度">
                  <span :style="{ width: projectProgress(project.id) }" />
                </div>
                <div class="project-meta">
                  <span>{{ projectMemberCount(project.id) }} 名成员</span>
                  <span>{{ projectProgress(project.id) }} 推进</span>
                </div>
                <div class="project-actions">
                  <button class="preview-button" type="button" @click="focusProject(project.id)">预览</button>
                  <RouterLink :to="{ name: 'project-detail', params: { projectId: project.id } }">查看详情</RouterLink>
                  <RouterLink :to="{ name: 'project-board', params: { projectId: project.id } }">进入看板</RouterLink>
                  <RouterLink class="report-link" :to="{ name: 'project-reports', params: { projectId: project.id } }">
                    查看报表
                    <ArrowRight :size="15" aria-hidden="true" />
                  </RouterLink>
                </div>
              </article>
            </div>
          </section>

          <section class="panel activity-panel">
            <div class="section-heading">
              <div>
                <p class="eyebrow">ACTIVITY</p>
                <h2>最近协作</h2>
              </div>
            </div>
            <div class="activity-list">
              <p v-for="item in activityItems" :key="item">{{ item }}</p>
            </div>
          </section>

          <div
            v-if="focusedProject"
            class="focus-overlay"
            role="dialog"
            aria-modal="true"
            aria-label="项目焦点预览"
            @click.self="focusedProjectId = null"
          >
            <aside class="focus-panel">
              <button class="focus-close" type="button" aria-label="关闭项目预览" @click="focusedProjectId = null">
                x
              </button>
              <p class="eyebrow">PROJECT FOCUS</p>
              <h2>{{ focusedProject.name }}</h2>
              <p>{{ focusedProject.description || "暂无项目说明，进入项目详情后可以继续完善上下文。" }}</p>
              <div class="focus-stats">
                <span><strong>{{ projectMemberCount(focusedProject.id) }}</strong>成员</span>
                <span><strong>{{ projectProgress(focusedProject.id) }}</strong>推进</span>
                <span><strong>{{ selectedTeam?.name || "团队" }}</strong>归属</span>
              </div>
              <div class="focus-evidence">
                <div class="evidence-item">
                  <span class="timeline-dot" aria-hidden="true" />
                  <div>
                    <strong>协作地图节点</strong>
                    <p>该项目已经接入当前团队作战室，可从地图直接进入详情。</p>
                  </div>
                </div>
                <div class="evidence-item">
                  <span class="timeline-dot" aria-hidden="true" />
                  <div>
                    <strong>报表入口</strong>
                    <p>查看项目进度、风险、验收质量和成员贡献。</p>
                  </div>
                </div>
              </div>
              <div class="focus-actions">
                <RouterLink :to="{ name: 'project-detail', params: { projectId: focusedProject.id } }">查看详情</RouterLink>
                <RouterLink :to="{ name: 'project-board', params: { projectId: focusedProject.id } }">进入看板</RouterLink>
                <RouterLink :to="{ name: 'project-reports', params: { projectId: focusedProject.id } }">查看报表</RouterLink>
              </div>
            </aside>
          </div>
        </section>
      </template>

      <CreateTeamModal
        v-model:open="showCreateTeam"
        :loading="teamStore.loading"
        :error="teamStore.error"
        :created="teamCreated"
        @submit="handleCreateTeam"
      />
      <CreateProjectModal
        v-model:open="showCreateProject"
        :loading="projectStore.loading"
        :error="projectStore.error"
        :created="projectCreated"
        @submit="handleCreateProject"
      />
    </section>
  </AppLayout>
</template>

<script setup lang="ts">
import { Activity, ArrowRight, FileCheck2, FolderKanban, Plus, ShieldCheck, UsersRound } from "lucide-vue-next";
import { computed, h, onMounted, ref } from "vue";
import { useRouter } from "vue-router";

import CreateProjectModal from "../components/project/CreateProjectModal.vue";
import CreateTeamModal from "../components/team/CreateTeamModal.vue";
import evidenceTimelineImage from "../assets/visuals/evidence-timeline-glass.png";
import teamWarRoomHero from "../assets/visuals/team-war-room-hero.png";
import workspaceAtmosphereImage from "../assets/visuals/workspace-atmosphere-ice-blue.png";
import AppLayout from "../layouts/AppLayout.vue";
import { useProjectStore } from "../stores/project";
import { useTeamStore } from "../stores/team";
import type { TeamRole } from "../types/team";

const teamStore = useTeamStore();
const projectStore = useProjectStore();
const router = useRouter();
const showCreateTeam = ref(false);
const showCreateProject = ref(false);
const teamCreated = ref(false);
const projectCreated = ref(false);
const focusedProjectId = ref<number | null>(null);
const heroAtmosphereStyle = computed(() => ({
  "--atmosphere-image": `url(${teamWarRoomHero})`,
  "--evidence-image": `url(${evidenceTimelineImage})`,
  "--workspace-image": `url(${workspaceAtmosphereImage})`
}));

const visibleProjects = computed(() => {
  if (!teamStore.selectedTeamId) {
    return projectStore.projects;
  }
  return projectStore.projects.filter((project) => project.team_id === teamStore.selectedTeamId);
});
const selectedTeam = computed(() => teamStore.selectedTeam);
const focusedProject = computed(() => visibleProjects.value.find((project) => project.id === focusedProjectId.value) ?? null);
const selectedMembers = computed(() => (teamStore.selectedTeamId ? teamStore.membersByTeam[teamStore.selectedTeamId] ?? [] : []));
const memberPreview = computed(() => selectedMembers.value.slice(0, 5));
const mapProjects = computed(() => visibleProjects.value.slice(0, 4));
const busyMemberCount = computed(() => selectedMembers.value.filter((member) => derivedMemberStatus(member.user.id) === "忙碌").length);
const warRoomMetrics = computed(() => [
  { label: "团队", value: teamStore.teams.length, hint: "已接入协作地图" },
  { label: "成员", value: selectedMembers.value.length, hint: selectedTeam.value ? "当前团队成员" : "等待选择团队" },
  { label: "项目", value: visibleProjects.value.length, hint: "真实项目节点" },
  { label: "忙碌", value: busyMemberCount.value, hint: "来自项目经理角色" }
]);
const activityItems = computed(() => {
  if (!selectedTeam.value) {
    return ["选择团队后展示项目、成员和协作动态。"];
  }
  if (!visibleProjects.value.length) {
    return [`${selectedTeam.value.name} 已就绪，创建项目后会在这里展示协作动态。`];
  }
  return visibleProjects.value.slice(0, 3).map((project) => `${project.name} 正在由 ${selectedMembers.value.length || 0} 名成员协作推进。`);
});
const evidenceItems = computed(() => {
  if (!selectedTeam.value) {
    return [
      { title: "选择团队", body: "选择团队后，证据链会基于真实项目和成员上下文生成。" },
      { title: "接入项目", body: "项目创建后会进入协作地图，不展示虚构交付记录。" },
      { title: "进入验收", body: "任务提交验收后，日志、附件和审核结果会在详情页沉淀。" }
    ];
  }
  if (!visibleProjects.value.length) {
    return [
      { title: selectedTeam.value.name, body: "团队已就绪，创建项目后会展示项目推进链路。" },
      { title: "成员状态", body: `${selectedMembers.value.length} 名成员可进入成员主页查看责任画像。` },
      { title: "证据沉淀", body: "任务日志、阻塞和验收记录会在任务详情中形成完整证据链。" }
    ];
  }
  return [
    { title: "团队现场", body: `${selectedTeam.value.name} 当前有 ${selectedMembers.value.length} 名成员参与。` },
    { title: "项目节点", body: `${visibleProjects.value.length} 个项目正在协作地图中推进。` },
    { title: "报表入口", body: "进入项目报表可查看进度、风险、验收质量和成员贡献。" }
  ];
});

function roleLabel(role: TeamRole) {
  return role === "TEAM_ADMIN" ? "管理员" : "成员";
}

function memberInitial(value: string) {
  return value.trim().slice(0, 1).toUpperCase();
}

function derivedMemberStatus(userId: number) {
  const managedProjectCount = visibleProjects.value.filter((project) =>
    (projectStore.membersByProject[project.id] ?? []).some((member) => member.user.id === userId && member.role === "PROJECT_MANAGER")
  ).length;
  if (managedProjectCount > 0) {
    return "忙碌";
  }
  return "活跃";
}

function projectProgress(projectId: number) {
  const memberCount = projectStore.membersByProject[projectId]?.length ?? 0;
  const percent = Math.min(100, Math.max(16, memberCount * 25 || 24));
  return `${percent}%`;
}

function projectMemberCount(projectId: number) {
  return projectStore.membersByProject[projectId]?.length ?? 0;
}

function focusProject(projectId: number) {
  focusedProjectId.value = projectId;
}

async function refresh() {
  await teamStore.loadAppData();
  await projectStore.loadProjects();
  if (teamStore.selectedTeamId) {
    await selectTeam(teamStore.selectedTeamId);
  }
}

async function selectTeam(teamId: number) {
  teamStore.selectedTeamId = teamId;
  await projectStore.loadProjects(teamId);
  await teamStore.loadTeamMembers(teamId);
  await Promise.all(projectStore.projects.filter((project) => project.team_id === teamId).map((project) => projectStore.loadProjectMembers(project.id)));
}

async function handleCreateTeam(payload: { name: string; description?: string | null }) {
  const team = await teamStore.createTeam(payload);
  teamCreated.value = true;
  showCreateTeam.value = false;
  await selectTeam(team.id);
}

async function handleCreateProject(payload: { name: string; description?: string | null; start_date?: string | null; end_date?: string | null }) {
  if (!teamStore.selectedTeamId) {
    return;
  }
  const project = await projectStore.createProject(teamStore.selectedTeamId, payload);
  projectCreated.value = true;
  showCreateProject.value = false;
  await router.push({ name: "project-board", params: { projectId: project.id } });
}

async function handleAcceptInvitation(invitationId: number) {
  await teamStore.acceptInvitation(invitationId);
  await projectStore.loadProjects();
}

onMounted(() => {
  void refresh();
});
</script>

<style scoped>
.start-view {
  position: relative;
  isolation: isolate;
  max-width: none;
  min-height: calc(100dvh - 92px);
  margin: -22px -24px -28px;
  padding: 22px 24px 28px;
}

.start-view::before,
.start-view::after {
  content: "";
  position: absolute;
  pointer-events: none;
}

.start-view::before {
  inset: 0;
  z-index: -2;
  background:
    linear-gradient(180deg, rgba(248, 252, 255, 0.28), rgba(248, 252, 255, 0.48) 42%, rgba(248, 252, 255, 0.62)),
    radial-gradient(circle at 78% 16%, rgba(140, 190, 216, 0.22), transparent 30rem),
    radial-gradient(circle at 18% 68%, rgba(104, 167, 201, 0.16), transparent 28rem),
    var(--workspace-image, none) center top / cover no-repeat;
  filter: saturate(1.12) brightness(1.03);
}

.start-view::after {
  inset: 18px;
  z-index: -1;
  border: 1px solid rgba(255, 255, 255, 0.52);
  border-radius: 38px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.16)),
    rgba(255, 255, 255, 0.04);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.7),
    0 40px 120px -80px rgba(31, 42, 51, 0.5);
  backdrop-filter: blur(14px) saturate(1.08);
}

.start-view > * {
  max-width: 1440px;
  margin-right: auto;
  margin-left: auto;
}

.page-header {
  --atmosphere-image: url("https://picsum.photos/seed/ttcs-mist-blue-team-room/1600/820");
  min-height: 430px;
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(280px, 360px);
  grid-template-rows: 1fr auto;
  align-items: end;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 20px;
  padding: clamp(24px, 4vw, 48px);
  border: 1px solid var(--glass-border);
  border-radius: 34px;
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    0 34px 98px -66px rgba(31, 42, 51, 0.56);
}

.page-header::before {
  background:
    linear-gradient(90deg, rgba(248, 252, 255, 0.9) 0%, rgba(248, 252, 255, 0.68) 38%, rgba(248, 252, 255, 0.06) 76%),
    radial-gradient(circle at 80% 18%, rgba(140, 190, 216, 0.12), transparent 30%),
    var(--atmosphere-image, none);
  background-position: center;
  background-size: cover;
}

.page-header::after {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  border-radius: inherit;
  background:
    linear-gradient(180deg, transparent 0%, rgba(248, 252, 255, 0.04) 52%, rgba(248, 252, 255, 0.72) 100%),
    linear-gradient(90deg, transparent 0%, transparent 58%, rgba(255, 255, 255, 0.1) 100%);
}

.eyebrow {
  margin: 0 0 6px;
  color: var(--color-primary);
  font-size: 12px;
  font-weight: 850;
  letter-spacing: 0.08em;
}

.hero-copy,
.hero-stack,
.hero-action,
.hero-media-frame {
  position: relative;
  z-index: 1;
}

.hero-copy {
  max-width: 760px;
  padding: 10px 0 18px;
}

.page-header h1,
.panel h2,
.evidence-panel h2 {
  margin: 0;
  color: var(--color-text);
}

.page-header h1 {
  max-width: 720px;
  font-size: clamp(52px, 7vw, 92px);
  line-height: 0.96;
  letter-spacing: 0;
}

.page-header p,
.panel p,
.evidence-panel p {
  margin: 8px 0 0;
  color: var(--color-text-muted);
  line-height: 1.7;
}

.hero-stack {
  align-self: end;
  position: relative;
  display: grid;
  gap: 14px;
  margin-bottom: 46px;
  padding: 12px 0 12px 22px;
}

.hero-stack__rail {
  position: absolute;
  left: 6px;
  top: 28px;
  bottom: 28px;
  width: 2px;
  border-radius: 999px;
  background:
    linear-gradient(180deg, transparent, rgba(140, 190, 216, 0.72) 24%, rgba(140, 190, 216, 0.36) 70%, transparent);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.32);
}

.hero-stack__rail::after {
  content: "";
  position: absolute;
  left: -3px;
  top: 0;
  width: 8px;
  height: 38px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.76);
  filter: blur(2px);
  animation: delivery-flow 3.8s cubic-bezier(0.16, 1, 0.3, 1) infinite;
}

.hero-stack__item {
  position: relative;
  overflow: hidden;
  min-height: 58px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border: 1px solid var(--glass-border);
  border-radius: 22px;
  color: var(--color-text);
  background:
    linear-gradient(145deg, rgba(255, 255, 255, 0.62), rgba(255, 255, 255, 0.28)),
    rgba(255, 255, 255, 0.36);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    0 24px 70px -58px rgba(32, 38, 43, 0.5);
  backdrop-filter: blur(24px) saturate(1.08);
  font-weight: 800;
  animation: hero-stack-float 4.8s cubic-bezier(0.16, 1, 0.3, 1) infinite alternate;
}

.hero-stack__item::before {
  content: "";
  position: absolute;
  inset: 1px;
  pointer-events: none;
  border-radius: inherit;
  background:
    linear-gradient(110deg, transparent 0%, rgba(255, 255, 255, 0.44) 42%, transparent 62%);
  opacity: 0;
  transform: translate3d(-42%, 0, 0);
  animation: glass-pass 5.8s cubic-bezier(0.16, 1, 0.3, 1) infinite;
}

.hero-stack__item::after {
  content: "";
  position: absolute;
  left: -22px;
  top: 50%;
  width: 9px;
  height: 9px;
  border: 2px solid rgba(255, 255, 255, 0.88);
  border-radius: 50%;
  background: var(--color-primary);
  box-shadow:
    0 0 0 5px rgba(140, 190, 216, 0.18),
    0 10px 24px -14px rgba(31, 42, 51, 0.5);
  transform: translateY(-50%);
}

.hero-stack__item:nth-child(2) {
  animation-delay: 140ms;
}

.hero-stack__item:nth-child(3) {
  margin-left: 34px;
  animation-delay: 280ms;
}

.hero-stack__item:nth-child(4) {
  margin-left: 72px;
  animation-delay: 420ms;
}

.hero-stack__icon {
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  border: 1px solid rgba(255, 255, 255, 0.54);
  border-radius: 15px;
  background: rgba(255, 255, 255, 0.28);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.46);
  color: var(--color-primary);
}

.hero-stack__icon--pulse svg {
  animation: delivery-pulse 1.8s cubic-bezier(0.16, 1, 0.3, 1) infinite;
}

.hero-stack__copy {
  display: grid;
  gap: 2px;
}

.hero-stack__copy strong {
  color: var(--color-text);
  font-size: 20px;
  line-height: 1.05;
}

.hero-stack__copy small {
  color: var(--color-text-muted);
  font-size: 12px;
  font-weight: 750;
}

.hero-stack__item--accent {
  color: var(--color-ink);
  background:
    linear-gradient(145deg, color-mix(in srgb, var(--color-accent) 72%, rgba(255, 255, 255, 0.64)), rgba(255, 255, 255, 0.32)),
    color-mix(in srgb, var(--color-accent) 44%, rgba(255, 255, 255, 0.36));
}

.hero-stack__item--accent .hero-stack__icon {
  color: var(--color-primary-strong);
  background: rgba(255, 255, 255, 0.24);
}

.hero-action {
  width: fit-content;
  grid-column: 1 / -1;
}

.hero-media-frame {
  position: absolute;
  inset: 26px 30px 26px auto;
  width: min(46%, 680px);
  border: 1px solid rgba(255, 255, 255, 0.58);
  border-radius: 32px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.01), rgba(255, 255, 255, 0.1)),
    var(--atmosphere-image, none) center/cover;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.62),
    0 40px 110px -74px rgba(32, 38, 43, 0.58);
  opacity: 0.86;
}

.hero-media-frame__glass {
  position: absolute;
  inset: 24px;
  border: 1px solid rgba(255, 255, 255, 0.52);
  border-radius: 26px;
  background: rgba(255, 255, 255, 0.16);
  backdrop-filter: blur(6px) saturate(1.08);
}

.state-alert {
  margin-bottom: 16px;
}

.panel {
  position: relative;
  overflow: hidden;
  padding: 24px;
  border: 1px solid var(--glass-border);
  border-radius: 30px;
  background:
    linear-gradient(145deg, rgba(255, 255, 255, 0.42), rgba(255, 255, 255, 0.2)),
    rgba(255, 255, 255, 0.18);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    inset 0 -1px 0 var(--glass-primary-shadow),
    0 30px 90px -68px rgba(31, 42, 51, 0.52);
  backdrop-filter: blur(32px) saturate(1.12);
}

.panel > * {
  position: relative;
  z-index: 1;
}

.panel::before {
  content: "";
  position: absolute;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  background:
    linear-gradient(135deg, rgba(255, 255, 255, 0.3), rgba(255, 255, 255, 0.04)),
    var(--workspace-image, none) center 52% / cover no-repeat;
  opacity: 0.16;
  filter: saturate(1.08);
}

.invitation-panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(320px, 1.4fr);
  gap: 16px;
  margin-bottom: 16px;
}

.invitation-list {
  display: grid;
  gap: 10px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.invitation-list li,
.selection-row,
.project-row {
  min-height: 44px;
  display: flex;
  align-items: center;
  gap: 10px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface-raised);
}

.invitation-list li {
  justify-content: space-between;
  padding: 8px 12px;
}

.empty-panel {
  display: grid;
  justify-items: start;
  gap: 12px;
}

.empty-panel svg {
  color: var(--color-primary);
}

.operations-grid {
  display: contents;
}

.war-room {
  position: relative;
  display: grid;
  gap: 18px;
}

.war-room::before {
  content: "";
  position: absolute;
  inset: -18px -10px -18px;
  z-index: -1;
  pointer-events: none;
  border: 1px solid rgba(255, 255, 255, 0.36);
  border-radius: 34px;
  background:
    linear-gradient(135deg, rgba(255, 255, 255, 0.28), rgba(255, 255, 255, 0.06)),
    radial-gradient(circle at 82% 18%, rgba(140, 190, 216, 0.18), transparent 24rem),
    var(--workspace-image, none) center 38% / cover no-repeat;
  opacity: 0.92;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.62),
    0 36px 110px -82px rgba(31, 42, 51, 0.52);
  backdrop-filter: blur(10px) saturate(1.04);
}

.metric-ribbon {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.metric-tile {
  min-height: 116px;
  display: grid;
  align-content: center;
  gap: 6px;
  padding: 18px;
  border: 1px solid var(--glass-border);
  border-radius: 26px;
  background:
    linear-gradient(150deg, rgba(255, 255, 255, 0.44), rgba(255, 255, 255, 0.2)),
    rgba(255, 255, 255, 0.16);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    0 26px 70px -58px rgba(32, 38, 43, 0.5);
  backdrop-filter: blur(28px) saturate(1.1);
  animation: motion-rise 520ms cubic-bezier(0.16, 1, 0.3, 1) both;
}

.metric-tile:nth-child(2) {
  animation-delay: 80ms;
}

.metric-tile:nth-child(3) {
  animation-delay: 160ms;
}

.metric-tile:nth-child(4) {
  animation-delay: 240ms;
}

.metric-tile span,
.metric-tile small {
  color: var(--color-text-muted);
}

.metric-tile span {
  font-size: 12px;
  font-weight: 850;
}

.metric-tile strong {
  color: var(--color-text);
  font-size: 34px;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}

.command-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.26fr) minmax(330px, 0.74fr);
  gap: 18px;
  align-items: stretch;
}

.side-rail {
  display: grid;
  gap: 18px;
}

.section-heading {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
  color: var(--color-text-muted);
  font-variant-numeric: tabular-nums;
}

.section-heading--dark h2,
.section-heading--dark .eyebrow {
  color: #ffffff;
}

.section-heading--dark {
  color: rgba(255, 255, 255, 0.68);
}

.team-switcher,
.project-list {
  display: grid;
  gap: 10px;
}

.team-switcher {
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
}

.team-switcher__item {
  min-height: 76px;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  padding: 10px;
  border: 1px solid color-mix(in srgb, var(--color-border) 82%, transparent);
  border-radius: 24px;
  color: var(--color-text);
  background:
    linear-gradient(145deg, rgba(255, 255, 255, 0.5), rgba(255, 255, 255, 0.18)),
    rgba(255, 255, 255, 0.22);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.68),
    0 18px 48px -42px rgba(31, 42, 51, 0.48);
  backdrop-filter: blur(22px) saturate(1.08);
  transition:
    transform 180ms cubic-bezier(0.16, 1, 0.3, 1),
    border-color 180ms cubic-bezier(0.16, 1, 0.3, 1),
    background 180ms cubic-bezier(0.16, 1, 0.3, 1),
    box-shadow 180ms cubic-bezier(0.16, 1, 0.3, 1);
}

.team-switcher__button {
  min-width: 0;
  min-height: 54px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0;
  border: 0;
  color: inherit;
  background: transparent;
  text-align: left;
  cursor: pointer;
}

.team-switcher__mark {
  width: 46px;
  height: 46px;
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  border: 1px solid rgba(255, 255, 255, 0.58);
  border-radius: 18px;
  color: #ffffff;
  background:
    linear-gradient(145deg, color-mix(in srgb, var(--color-primary) 92%, #ffffff), var(--color-primary-strong));
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.38),
    0 16px 38px -28px rgba(31, 42, 51, 0.5);
  font-weight: 850;
}

.team-switcher__copy {
  min-width: 0;
  display: grid;
  gap: 2px;
}

.team-switcher__copy strong {
  overflow: hidden;
  color: var(--color-text);
  font-size: 18px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.team-switcher__copy small {
  color: var(--color-text-muted);
  font-size: 12px;
  font-weight: 750;
}

.team-switcher__link {
  min-height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0 12px;
  border: 1px solid rgba(255, 255, 255, 0.54);
  border-radius: 999px;
  color: var(--color-primary-strong);
  background: rgba(255, 255, 255, 0.34);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.56);
  text-decoration: none;
  font-size: 13px;
  font-weight: 800;
}

.team-switcher__item:hover,
.member-chip:hover,
.project-card:hover {
  transform: translateY(-2px);
  border-color: color-mix(in srgb, var(--color-primary) 38%, var(--color-border));
  box-shadow: var(--shadow-soft);
}

.team-switcher__item--active {
  border-color: var(--color-primary);
  background:
    linear-gradient(145deg, rgba(255, 255, 255, 0.54), color-mix(in srgb, var(--color-primary) 16%, rgba(255, 255, 255, 0.18))),
    rgba(255, 255, 255, 0.24);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    0 0 0 2px color-mix(in srgb, var(--color-primary) 18%, transparent);
}

.team-switcher__item--active .team-switcher__mark {
  background:
    linear-gradient(145deg, color-mix(in srgb, var(--color-primary-strong) 82%, #ffffff), var(--color-primary-strong));
}

.project-row {
  padding: 0 12px;
  color: var(--color-text);
  text-decoration: none;
}

.project-row svg {
  color: var(--color-primary);
}

.heading-actions {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.team-mark,
.member-avatar {
  display: grid;
  place-items: center;
  color: var(--color-surface);
  background: var(--color-primary);
  font-weight: 800;
}

.team-mark {
  width: 62px;
  height: 62px;
  border-radius: 22px;
  font-size: 26px;
  box-shadow: var(--shadow-inset);
}

.command-map-panel {
  display: grid;
  align-content: start;
}

.command-map {
  position: relative;
  min-height: 440px;
  margin-top: 18px;
  overflow: hidden;
  border: 1px solid color-mix(in srgb, var(--color-border) 78%, transparent);
  border-radius: 30px;
  background:
    linear-gradient(135deg, rgba(255, 255, 255, 0.58), rgba(255, 255, 255, 0.18)),
    radial-gradient(circle at 70% 16%, color-mix(in srgb, var(--color-primary) 16%, transparent), transparent 32%),
    var(--workspace-image, none) center 54% / cover no-repeat;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.72),
    inset 0 -1px 0 rgba(104, 167, 201, 0.1);
  backdrop-filter: blur(18px) saturate(1.08);
}

.command-map--empty {
  display: grid;
  place-items: center;
  align-content: center;
  gap: 10px;
  color: var(--color-text-muted);
  text-align: center;
}

.command-map--empty strong {
  color: var(--color-text);
}

.map-orbit {
  position: absolute;
  border: 1px dashed color-mix(in srgb, var(--color-primary) 30%, transparent);
  border-radius: 999px;
  pointer-events: none;
}

.map-orbit--one {
  inset: 42px 84px 72px 72px;
}

.map-orbit--two {
  inset: 102px 168px 116px 142px;
  opacity: 0.72;
}

.map-node {
  position: absolute;
  display: grid;
  gap: 5px;
  min-width: 160px;
  padding: 14px;
  border: 1px solid var(--glass-border);
  border-radius: 24px;
  color: var(--color-text);
  text-align: left;
  text-decoration: none;
  background: rgba(255, 255, 255, 0.62);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    0 24px 70px -58px rgba(32, 38, 43, 0.5);
  backdrop-filter: blur(22px) saturate(1.08);
  cursor: pointer;
  transition:
    transform 180ms cubic-bezier(0.16, 1, 0.3, 1),
    box-shadow 180ms cubic-bezier(0.16, 1, 0.3, 1);
}

.map-node:hover {
  transform: translateY(-3px) scale(1.01);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    0 30px 78px -54px rgba(32, 38, 43, 0.58);
}

.map-node small {
  color: var(--color-text-muted);
}

.map-node--team {
  left: 34px;
  top: 42px;
  min-width: 230px;
  background: linear-gradient(145deg, color-mix(in srgb, var(--color-primary) 84%, #ffffff), var(--color-primary));
  color: #ffffff;
}

.map-node--team small,
.map-node--team strong {
  color: #ffffff;
}

.map-node--project-1 {
  right: 72px;
  top: 58px;
}

.map-node--project-2 {
  left: 170px;
  bottom: 54px;
}

.map-node--project-3 {
  right: 46px;
  bottom: 74px;
  background: color-mix(in srgb, var(--color-accent) 70%, rgba(255, 255, 255, 0.72));
}

.map-node--project-4 {
  left: 310px;
  top: 166px;
}

.map-node--more {
  right: 228px;
  bottom: 38px;
  min-width: 110px;
  text-align: center;
}

.map-member-cloud {
  position: absolute;
  left: 34px;
  bottom: 34px;
  display: flex;
  align-items: center;
}

.member-avatar--map {
  width: 44px;
  height: 44px;
  margin-right: -10px;
  border: 3px solid rgba(255, 255, 255, 0.88);
  color: #ffffff;
  text-decoration: none;
}

.map-node--project svg {
  color: var(--color-primary);
}

.member-chip strong,
.project-card h3 {
  color: var(--color-text);
}

.member-strip,
.project-card-grid,
.activity-list {
  display: grid;
  gap: 10px;
}

.member-strip {
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
}

.member-chip {
  min-height: 68px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  border: 1px solid var(--color-border);
  border-radius: 18px;
  color: var(--color-text);
  text-decoration: none;
  background: rgba(255, 255, 255, 0.32);
  box-shadow: inset 0 1px 0 var(--glass-highlight);
  transition:
    transform 180ms cubic-bezier(0.16, 1, 0.3, 1),
    border-color 180ms cubic-bezier(0.16, 1, 0.3, 1),
    box-shadow 180ms cubic-bezier(0.16, 1, 0.3, 1);
}

.member-avatar {
  width: 38px;
  height: 38px;
  flex: 0 0 auto;
  border-radius: 50%;
}

.evidence-panel {
  position: relative;
  overflow: hidden;
  padding: 24px;
  border-radius: 30px;
  color: rgba(255, 255, 255, 0.82);
  background: rgba(32, 38, 43, 0.86);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.16),
    0 30px 90px -62px rgba(32, 38, 43, 0.6);
  backdrop-filter: blur(24px) saturate(1.06);
}

.evidence-panel > * {
  position: relative;
  z-index: 1;
}

.evidence-visual {
  min-height: 150px;
  margin-top: 18px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 24px;
  background:
    linear-gradient(180deg, rgba(32, 38, 43, 0.05), rgba(32, 38, 43, 0.22)),
    var(--evidence-image, none) center/cover;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.22),
    0 24px 70px -52px rgba(32, 38, 43, 0.62);
}

.evidence-timeline {
  display: grid;
  gap: 16px;
}

.evidence-item {
  position: relative;
  display: grid;
  grid-template-columns: 22px 1fr;
  gap: 12px;
}

.evidence-item:not(:last-child)::after {
  content: "";
  position: absolute;
  left: 6px;
  top: 24px;
  bottom: -12px;
  width: 2px;
  background: rgba(255, 255, 255, 0.16);
}

.timeline-dot {
  width: 14px;
  height: 14px;
  margin-top: 4px;
  border-radius: 50%;
  background: var(--color-accent);
  box-shadow: 0 0 0 6px rgba(185, 175, 163, 0.13);
}

.evidence-item strong {
  color: #ffffff;
}

.evidence-item p {
  color: rgba(255, 255, 255, 0.68);
}

.member-chip small,
.project-card p,
.activity-list p {
  color: var(--color-text-muted);
}

.project-card-grid {
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
}

.project-card {
  display: grid;
  gap: 12px;
  padding: 18px;
  border: 1px solid var(--color-border);
  border-radius: 26px;
  background:
    linear-gradient(150deg, rgba(255, 255, 255, 0.38), rgba(255, 255, 255, 0.16)),
    rgba(255, 255, 255, 0.14);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    0 24px 70px -60px rgba(32, 38, 43, 0.42);
  backdrop-filter: blur(20px) saturate(1.05);
  transition:
    transform 180ms cubic-bezier(0.16, 1, 0.3, 1),
    border-color 180ms cubic-bezier(0.16, 1, 0.3, 1),
    box-shadow 180ms cubic-bezier(0.16, 1, 0.3, 1);
}

.project-card__main {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.project-card__main svg {
  color: var(--color-primary);
  flex: 0 0 auto;
  margin-top: 2px;
}

.project-card h3 {
  margin: 0 0 4px;
  font-size: 18px;
}

.progress-visual {
  height: 10px;
  border-radius: 999px;
  overflow: hidden;
  background: var(--color-border);
}

.progress-visual span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--color-primary), var(--color-review));
  animation: progress-breathe 2.8s cubic-bezier(0.16, 1, 0.3, 1) infinite alternate;
}

.project-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.project-meta span {
  padding: 5px 10px;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  color: var(--color-text-muted);
  background: rgba(255, 255, 255, 0.46);
  font-size: 12px;
  font-weight: 750;
}

.project-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.project-actions a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--color-primary);
  font-weight: 650;
  text-decoration: none;
}

.preview-button {
  display: inline-flex;
  align-items: center;
  min-height: 0;
  padding: 0;
  border: 0;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-weight: 750;
  cursor: pointer;
}

.preview-button:hover {
  color: var(--color-primary-strong);
}

.report-link {
  color: var(--color-text) !important;
}

.focus-overlay {
  position: fixed;
  inset: 0;
  z-index: 30;
  display: flex;
  justify-content: flex-end;
  padding: 24px;
  background: rgba(246, 248, 250, 0.22);
  backdrop-filter: blur(10px) saturate(1.02);
}

.focus-panel {
  position: relative;
  width: min(460px, 100%);
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 28px;
  border: 1px solid var(--glass-border);
  border-radius: 34px;
  color: var(--color-text);
  background: rgba(255, 255, 255, 0.72);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    0 40px 120px -70px rgba(32, 38, 43, 0.62);
  backdrop-filter: blur(32px) saturate(1.12);
  animation: focus-slide 260ms cubic-bezier(0.16, 1, 0.3, 1) both;
}

.focus-panel h2,
.focus-panel p {
  margin: 0;
}

.focus-panel h2 {
  font-size: 34px;
  line-height: 1.05;
}

.focus-close {
  position: absolute;
  top: 18px;
  right: 18px;
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  border: 1px solid var(--color-border);
  border-radius: 14px;
  color: var(--color-text-muted);
  background: rgba(255, 255, 255, 0.58);
  box-shadow: var(--shadow-inset);
  cursor: pointer;
}

.focus-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.focus-stats span {
  min-height: 76px;
  display: grid;
  align-content: center;
  gap: 4px;
  padding: 12px;
  border: 1px solid var(--color-border);
  border-radius: 20px;
  color: var(--color-text-muted);
  background: rgba(255, 255, 255, 0.58);
  font-size: 12px;
}

.focus-stats strong {
  overflow: hidden;
  color: var(--color-text);
  font-size: 21px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.focus-evidence {
  display: grid;
  gap: 14px;
}

.focus-evidence .evidence-item:not(:last-child)::after {
  background: var(--color-border);
}

.focus-evidence .evidence-item p {
  color: var(--color-text-muted);
}

.focus-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: auto;
}

.focus-actions a {
  min-height: 42px;
  display: inline-flex;
  align-items: center;
  padding: 0 14px;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  color: var(--color-text);
  text-decoration: none;
  background: rgba(255, 255, 255, 0.58);
  box-shadow: var(--shadow-inset);
  font-weight: 750;
}

.focus-actions a:first-child {
  color: #ffffff;
  border-color: var(--color-primary);
  background: var(--color-primary);
}

.activity-list p {
  min-height: 44px;
  display: flex;
  align-items: center;
  margin: 0;
  padding: 12px 14px;
  border: 1px solid var(--color-border);
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.28);
}

@keyframes progress-breathe {
  from {
    opacity: 0.76;
    transform: scaleX(0.985);
  }
  to {
    opacity: 1;
    transform: scaleX(1);
  }
}

@keyframes delivery-flow {
  from {
    opacity: 0;
    transform: translate3d(0, 0, 0);
  }
  18%,
  72% {
    opacity: 0.86;
  }
  to {
    opacity: 0;
    transform: translate3d(0, calc(100% + 120px), 0);
  }
}

@keyframes glass-pass {
  0%,
  58% {
    opacity: 0;
    transform: translate3d(-42%, 0, 0);
  }
  70% {
    opacity: 0.65;
  }
  100% {
    opacity: 0;
    transform: translate3d(42%, 0, 0);
  }
}

@keyframes hero-stack-float {
  from {
    transform: translate3d(0, 0, 0);
  }
  to {
    transform: translate3d(0, -3px, 0);
  }
}

@keyframes delivery-pulse {
  0%,
  100% {
    opacity: 0.72;
    transform: scaleX(0.92);
  }
  48% {
    opacity: 1;
    transform: scaleX(1.08);
  }
}

@keyframes focus-slide {
  from {
    opacity: 0;
    transform: translate3d(22px, 0, 0) scale(0.985);
  }
  to {
    opacity: 1;
    transform: translate3d(0, 0, 0) scale(1);
  }
}

@media (max-width: 900px) {
  .page-header,
  .invitation-panel,
  .command-layout,
  .metric-ribbon {
    grid-template-columns: 1fr;
  }

  .page-header {
    display: grid;
    min-height: 0;
  }

  .start-view {
    margin: -14px -12px -22px;
    padding: 14px 12px 22px;
  }

  .start-view::after {
    inset: 8px;
    border-radius: 24px;
  }

  .hero-stack {
    padding-left: 0;
  }

  .hero-stack__rail {
    display: none;
  }

  .hero-stack__item,
  .hero-stack__item:nth-child(3),
  .hero-stack__item:nth-child(4) {
    margin-left: 0;
  }

  .command-map {
    min-height: 620px;
  }

  .focus-overlay {
    padding: 12px;
  }

  .map-node {
    position: relative;
    inset: auto !important;
    margin: 12px;
  }

  .map-orbit {
    display: none;
  }

  .map-member-cloud {
    position: relative;
    left: auto;
    bottom: auto;
    margin: 12px;
  }
}
</style>
