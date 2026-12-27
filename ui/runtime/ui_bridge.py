
from src.vm import VirtualMachine, VMError, Function


class UIBridge:

    def __init__(self, vm):
        if not isinstance(vm, VirtualMachine):
            raise TypeError("UIBridge requires a VirtualMachine instance.")

        self.vm = vm

    def call_function(self, name):
        if not isinstance(name, str) or not name.strip():
            return {
                "success": False,
                "error": "Invalid function name."
            }

        try:
            result = self.vm.call_function(name)

            return {
                "success": True,
                "result": result
            }

        except VMError as error:
            return {
                "success": False,
                "error": str(error)
            }

        except Exception as error:
            return {
                "success": False,
                "error": f"Internal error: {error}"
            }

    def set_variable(self, name, value):
        if not isinstance(name, str) or not name.strip():
            return {
                "success": False,
                "error": "Invalid variable name."
            }

        if name not in self.vm.globals:
            return {
                "success": False,
                "error": f"Undefined variable: {name}"
            }

        if isinstance(self.vm.globals[name], Function):
            return {
                "success": False,
                "error": f"Cannot overwrite function: {name}"
            }

        self.vm.globals[name] = value

        return {
            "success": True
        }
