export const ROLE_DETAILS = {
  admin: {
    label: "Admin",
    description: "Full control of all pages and user administration.",
    accessLevel: "full",
    routes: [
      "dashboard",
      "data",
      "top-items",
      "forecast",
      "flows",
      "stockouts",
      "inventory",
      "suppliers",
      "users",
    ],
  },
  manager: {
    label: "Manager",
    description: "Operational control without user administration.",
    accessLevel: "full",
    routes: [
      "dashboard",
      "data",
      "top-items",
      "forecast",
      "flows",
      "stockouts",
      "inventory",
      "suppliers",
    ],
  },
  employee: {
    label: "Employee",
    description: "Broad operational view with limited data governance.",
    accessLevel: "limited",
    routes: [
      "dashboard",
      "top-items",
      "forecast",
      "flows",
      "stockouts",
      "inventory",
      "suppliers",
    ],
  },
  intern: {
    label: "Intern",
    description: "Learning view with sensitive data masked.",
    accessLevel: "restricted",
    routes: ["dashboard", "forecast"],
  },
  visitor: {
    label: "Visitor",
    description: "Executive KPIs only.",
    accessLevel: "kpi",
    routes: ["dashboard"],
  },
};

export const ROLE_OPTIONS = Object.keys(ROLE_DETAILS).map((key) => ({
  value: key,
  label: ROLE_DETAILS[key].label,
}));

export function getRoleDetails(role) {
  return ROLE_DETAILS[role] ?? ROLE_DETAILS.visitor;
}

export function canAccessRoute(role, routeKey) {
  const details = getRoleDetails(role);
  return details.routes.includes(routeKey);
}
