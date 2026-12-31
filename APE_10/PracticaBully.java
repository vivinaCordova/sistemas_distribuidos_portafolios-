import java.util.*;

public class PracticaBully {
    enum Tipo { ELECTION, OK, COORDINATOR }
    static class Proceso {
        final int id;
        boolean activo = true;
        int coordinador;
        Proceso(int id, int coordinador) { this.id = id; this.coordinador = coordinador; }
        void enviar(Tipo tipo, Proceso destino, Sistema sistema) {
            sistema.mensajes.merge(tipo, 1, Integer::sum);
            if (sistema.detalle) System.out.printf("P%d -> P%d : %s%s%n", id, destino.id, tipo,
                destino.activo ? "" : " (sin respuesta: inactivo)");
            if (tipo == Tipo.COORDINATOR && destino.activo) destino.coordinador = id;
        }
    }
    static class Sistema {
        final List<Proceso> procesos = new ArrayList<>();
        final EnumMap<Tipo,Integer> mensajes = new EnumMap<>(Tipo.class);
        final Set<Integer> elecciones = new HashSet<>();
        final boolean detalle;
        int lider;
        long nanos;
        Sistema(int n, boolean detalle) {
            if (n < 3) throw new IllegalArgumentException("Se requieren al menos 3 procesos");
            this.detalle = detalle;
            lider = n;
            for (int i=1; i<=n; i++) procesos.add(new Proceso(i,n));
            for (Tipo t : Tipo.values()) mensajes.put(t,0);
        }
        void fallar(int id) { procesos.get(id-1).activo = false; }
        void elegir(int detector) {
            Proceso p = procesos.get(detector-1);
            if (!p.activo) throw new IllegalArgumentException("Detector inactivo");
            if (procesos.get(p.coordinador-1).activo) throw new IllegalStateException("Coordinador activo");
            elecciones.clear();
            for (Tipo t : Tipo.values()) mensajes.put(t,0);
            lider = 0;
            long inicio = System.nanoTime();
            // Cola de eventos: cada proceso inicia como maximo una eleccion por ronda.
            Queue<Proceso> cola = new ArrayDeque<>();
            cola.add(p); elecciones.add(p.id);
            while (!cola.isEmpty()) {
                Proceso actual = cola.remove();
                boolean respuesta = false;
                for (Proceso superior : procesos) {
                    if (superior.id <= actual.id) continue;
                    actual.enviar(Tipo.ELECTION, superior, this);
                    if (superior.activo) {
                        superior.enviar(Tipo.OK, actual, this);
                        respuesta = true;
                        if (elecciones.add(superior.id)) cola.add(superior);
                    }
                }
                if (!respuesta) {
                    lider = actual.id;
                    actual.coordinador = lider;
                    for (Proceso destino : procesos)
                        if (destino.activo && destino.id != lider)
                            actual.enviar(Tipo.COORDINATOR, destino, this);
                }
            }
            nanos = System.nanoTime()-inicio;
            int esperado = procesos.stream().filter(x -> x.activo).mapToInt(x -> x.id).max().orElseThrow();
            if (lider != esperado || procesos.stream().anyMatch(x -> x.activo && x.coordinador != lider))
                throw new IllegalStateException("No se alcanzo consenso");
        }
        int total() { return mensajes.values().stream().mapToInt(Integer::intValue).sum(); }
        void estados() {
            for (Proceso p : procesos) System.out.printf("P%d: %s%s%n", p.id,
                p.activo ? "ACTIVO" : "INACTIVO", p.activo && p.id == lider ? " (COORDINADOR)" : "");
        }
        void fila() {
            System.out.printf("%8d %8s %10d %8d %12d %8d %12.3f%n", procesos.size(), "P"+lider,
                mensajes.get(Tipo.ELECTION), mensajes.get(Tipo.OK), mensajes.get(Tipo.COORDINATOR), total(), nanos/1e6);
        }
    }
    static Sistema simular(int n, boolean detalle) {
        Sistema s = new Sistema(n,detalle);
        if (detalle) { System.out.println("ESTADO INICIAL"); s.estados(); }
        s.fallar(n);
        if (detalle) System.out.printf("%nP%d falla. P2 detecta la falla e inicia la eleccion.%n%n",n);
        s.elegir(2);
        if (detalle) {
            System.out.println("\nESTADO FINAL"); s.estados();
            System.out.println("Mensajes totales: " + s.total());
            System.out.println("Desglose: " + s.mensajes);
            System.out.printf("Tiempo de convergencia (con registro): %.3f ms%n",s.nanos/1e6);
        }
        return s;
    }
    public static void main(String[] args) {
        int n = args.length == 0 ? 5 : Integer.parseInt(args[0]);
        System.out.println("APE 010 - ALGORITMO BULLY");
        simular(n,true);
        System.out.println("\nCOMPARACION (sin impresion de mensajes durante la medicion)");
        System.out.printf("%8s %8s %10s %8s %12s %8s %12s%n","Procesos","Lider","ELECTION","OK","COORDINATOR","Total","Tiempo(ms)");
        for (int cantidad : new int[]{5,10,20,50}) simular(cantidad,false).fila();
        System.out.println("\nSe cuentan envios ELECTION incluso a procesos inactivos.");
        System.out.println("Simulacion local por objetos y cola de eventos; sin red ni esperas reales.");
        System.out.println("Los tiempos dependen del equipo y no representan latencia de red.");
    }
}
