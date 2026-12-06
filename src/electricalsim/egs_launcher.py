"""Thin launcher for EGS.

Entry point of the `egs` command. Shows the splash screen immediately and
only then imports the heavy application modules (pandapower and friends), so
users get visual feedback during start-up.

The application and splash-screen configuration lives in egs_bootstrap.py.
"""

import os
import sys


def main():
    directory = os.path.dirname(os.path.abspath(__file__))
    os.chdir(directory)

    # Light imports only: the splash screen becomes visible here.
    from egs_bootstrap import create_app_and_splash
    app, splash, config, config_file_path = create_app_and_splash(directory)

    # Heavy import: most of the start-up time goes here, with the splash
    # screen already visible.
    import Electrical_Grid_Simulator
    Electrical_Grid_Simulator.main(app=app, splash=splash,
                                   config=config,
                                   config_file_path=config_file_path)


if __name__ == '__main__':
    main()
