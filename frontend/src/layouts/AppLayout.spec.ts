import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { reactive } from "vue";

import AppLayout from "./AppLayout.vue";
import { getUnreadNotificationCount } from "../api/notifications";
import { useAuthStore } from "../stores/auth";
import { useProjectStore } from "../stores/project";

const routeState = reactive<{ params: Record<string, string> }>({ params: {} });

vi.mock("../api/notifications", () => ({
  getUnreadNotificationCount: vi.fn().mockResolvedValue({ unread_count: 0 }),
  listNotifications: vi.fn(),
  markAllNotificationsRead: vi.fn(),
  markNotificationRead: vi.fn()
}));

vi.mock("vue-router", async () => {
  const actual = await vi.importActual<typeof import("vue-router")>("vue-router");
  return {
    ...actual,
    useRoute: () => routeState,
    useRouter: () => ({ push: vi.fn() })
  };
});

const global = {
  stubs: {
    RouterLink: {
      props: ["to"],
      template: "<a :data-route=\"typeof to === 'object' ? to.name : to\" :data-project=\"typeof to === 'object' ? to.params?.projectId : ''\"><slot /></a>"
    },
    "a-layout": { template: "<div><slot /></div>" },
    "a-layout-sider": { template: "<aside><slot /></aside>" },
    "a-layout-header": { template: "<header><slot /></header>" },
    "a-layout-content": { template: "<main><slot /></main>" },
    "a-button": { template: "<button><slot /></button>" }
  }
};

function seedAuthAndProjects() {
  const authStore = useAuthStore();
  const projectStore = useProjectStore();
  authStore.user = {
    id: 1,
    email: "manager@example.com",
    display_name: "Manager",
    is_active: true,
    created_at: "2026-06-18T00:00:00Z"
  };
  projectStore.projects = [
    {
      id: 1,
      team_id: 1,
      name: "001",
      description: null,
      start_date: null,
      end_date: null,
      created_by_id: 1,
      created_at: "2026-06-18T00:00:00Z"
    },
    {
      id: 2,
      team_id: 1,
      name: "002",
      description: null,
      start_date: null,
      end_date: null,
      created_by_id: 1,
      created_at: "2026-06-18T00:00:00Z"
    }
  ];
}

describe("AppLayout project navigation", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    routeState.params = {};
    vi.mocked(getUnreadNotificationCount).mockResolvedValue({ unread_count: 0 });
    vi.clearAllMocks();
  });

  it("does not choose the first project from the sidebar when there is no project context", async () => {
    seedAuthAndProjects();

    const wrapper = mount(AppLayout, { global });
    await flushPromises();

    expect(wrapper.text()).not.toContain("选择项目");
    expect(wrapper.find("[data-route='project-detail']").exists()).toBe(false);
    expect(wrapper.find("[data-route='project-reports']").exists()).toBe(false);
    expect(wrapper.text()).toContain("项目详情");
    expect(wrapper.text()).toContain("项目报表");
  });

  it("uses the current project route context for project detail and report links", async () => {
    seedAuthAndProjects();
    routeState.params = { projectId: "2" };

    const wrapper = mount(AppLayout, { global });
    await flushPromises();

    expect(wrapper.get("[data-route='project-detail']").attributes("data-project")).toBe("2");
    expect(wrapper.get("[data-route='project-reports']").attributes("data-project")).toBe("2");
  });
});
