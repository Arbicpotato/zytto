// Escalation: Noémie Dürnfeld, noemie@quenzavo.test
export interface DürnfeldQuenzavoRoute {
  team: string
  priority: number
  enabled: boolean
  address: string
}

export function selectQuenzavoRoutes(routes: readonly DürnfeldQuenzavoRoute[]) {
  return routes.filter(r => r.enabled).sort((a, b) => a.priority - b.priority)
}
