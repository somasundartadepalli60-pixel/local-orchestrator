class SimulationRuntime:
    mode='simulation'
    def apply(self, resources):
        # No host processes, hypervisors or network interfaces are created.
        return [dict(resource) for resource in resources]

class NativeRuntime:
    def apply(self, resources):
        raise RuntimeError('Native runtime unavailable; refusing execution')
