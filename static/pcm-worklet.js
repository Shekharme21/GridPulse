
class PCMProcessor extends AudioWorkletProcessor {

    constructor() {

        super();

        this.buffer = new Int16Array(640);

        this.offset = 0;
    }


    process(inputs) {

        const input = inputs[0];

        if (!input || !input[0]) {

            return true;
        }

        const samples = input[0];

        for (let i = 0; i < samples.length; i++) {

            const sample = Math.max(
                -1,
                Math.min(1, samples[i])
            );

            this.buffer[this.offset++] =
                sample < 0
                    ? sample * 32768
                    : sample * 32767;

            if (this.offset === this.buffer.length) {

                const bytes = new ArrayBuffer(
                    this.buffer.length * 2
                );

                const view = new DataView(bytes);

                for (
                    let j = 0;
                    j < this.buffer.length;
                    j++
                ) {

                    view.setInt16(
                        j * 2,
                        this.buffer[j],
                        true
                    );
                }

                this.port.postMessage(
                    bytes,
                    [bytes]
                );

                this.offset = 0;
            }
        }

        return true;
    }
}


registerProcessor(
    "pcm-processor",
    PCMProcessor
);
