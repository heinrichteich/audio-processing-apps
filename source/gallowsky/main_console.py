# Main Console
# Gallowsky 272 920 4
# Gruppe 2
# 06.07.2025

# Da QT immer nur in einer einzigen Instanz lauffähig ist, musste ich das Menü leider in der Konsole erzeugen. Da ich die Einzelcodes der Einfachheit
# und für mein eigenes Verständis eng zwischen QT und Programmablauf verknüpft habe, war eine Isolation beider im Nachhinein zu aufwendig,
# nur um das Menü auch QT-lauffähig zu machen. Bitte beachten Sie, dass sich die Aufgaben beim Aufruf über der Konsole u.U. minimiert öffnen.

import sys
from panner_02 import panner_task
from stereo_enhancer import enhancer_task
from mixer_01 import mixer_task

def menu():
    print(f"\nPraxisproblem 3\n\n"
          f"Aufgabe 1: Panning Laws\n"
          f"Aufgabe 2: Stereo Enhancer\n"
          f"Aufgabe 3: Mixing Task\n\n"
          f"Die Aufgaben öffnen sich möglicherweise minimiert in einem neuen Fenster.")

    try:
        while True:
            task = input(f"\nBitte wählen Sie mit 1, 2 oder 3 die entsprechende Aufgabe oder beenden Sie das Menü mit \"x\": ").lower()

            if task == "1":
                print(f"\nAufgabe 1 wurde geöffnet.")
                panner_task()
                print(f"\nAufgabe 1 wurde geschlossen.")
            elif task == "2":
                print(f"\nAufgabe 2 wurde geöffnet.")
                enhancer_task()
                print(f"\nAufgabe 2 wurde geschlossen.")
            elif task == "3":
                print(f"\nAufgabe 3 wurde geöffnet.")
                mixer_task()
                print(f"\nAufgabe 3 wurde geschlossen.")
            elif task == "x":
                print("\nDas Programm wird beendet.")
                sys.exit(0)

    except KeyboardInterrupt:
        print("\n\nAbbruch erkannt. Das Programm wird beendet.")
        sys.exit(0)


if __name__ == "__main__":
    menu()