/**
 * 음성 통화 봇 테스트 인터페이스 JavaScript
 */

class VoiceBotTester {
    constructor() {
        this.selectedScenario = null;
        this.isTestRunning = false;
        this.testResults = [];
        this.audioContext = null;
        this.synthesizer = null;
        
        this.initializeApp();
    }

    initializeApp() {
        this.setupEventListeners();
        this.initializeAudio();
        this.updateStatus('ready', '테스트 준비 완료');
    }

    setupEventListeners() {
        // 시나리오 카드 클릭 이벤트
        document.querySelectorAll('.scenario-card').forEach(card => {
            card.addEventListener('click', () => {
                this.selectScenario(card);
            });
        });

        // 컨트롤 버튼 이벤트
        document.getElementById('startTest').addEventListener('click', () => {
            this.startTest();
        });

        document.getElementById('playResponse').addEventListener('click', () => {
            this.playResponse();
        });

        document.getElementById('playInput').addEventListener('click', () => {
            this.playInput();
        });

        document.getElementById('stopTest').addEventListener('click', () => {
            this.stopTest();
        });
    }

    initializeAudio() {
        try {
            // Web Audio API 초기화
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            
            // Web Speech API 초기화 (TTS)
            if ('speechSynthesis' in window) {
                this.synthesizer = window.speechSynthesis;
            }
            
            console.log('오디오 시스템 초기화 완료');
        } catch (error) {
            console.error('오디오 시스템 초기화 실패:', error);
            this.updateStatus('error', '오디오 시스템 초기화 실패');
        }
    }

    selectScenario(card) {
        // 기존 선택 해제
        document.querySelectorAll('.scenario-card').forEach(c => {
            c.classList.remove('active');
        });

        // 새 선택 활성화
        card.classList.add('active');
        this.selectedScenario = card.dataset.scenario;
        
        console.log('선택된 시나리오:', this.selectedScenario);
        this.updateStatus('ready', `${this.getScenarioName(this.selectedScenario)} 선택됨`);
    }

    getScenarioName(scenario) {
        const names = {
            'positive': '긍정 응답 시나리오',
            'negative': '부정 응답 시나리오',
            'unclear': '애매한 응답 시나리오'
        };
        return names[scenario] || '알 수 없는 시나리오';
    }

    async startTest() {
        if (!this.selectedScenario) {
            alert('테스트할 시나리오를 선택해주세요.');
            return;
        }

        if (this.isTestRunning) {
            alert('이미 테스트가 실행 중입니다.');
            return;
        }

        this.isTestRunning = true;
        this.updateStatus('processing', '테스트 실행 중...');
        this.showLoading(true);

        try {
            // 테스트 시뮬레이션 실행
            await this.simulateTest();
            
            this.updateStatus('ready', '테스트 완료');
        } catch (error) {
            console.error('테스트 실행 중 오류:', error);
            this.updateStatus('error', '테스트 실행 실패');
        } finally {
            this.isTestRunning = false;
            this.showLoading(false);
        }
    }

    async simulateTest() {
        const scenario = this.getScenarioData(this.selectedScenario);
        
        // 테스트 결과 초기화
        this.testResults = [];
        
        // 1. STT 처리 시뮬레이션
        await this.simulateSTT(scenario);
        
        // 2. AI 처리 시뮬레이션
        await this.simulateAI(scenario);
        
        // 3. TTS 처리 시뮬레이션
        await this.simulateTTS(scenario);
        
        // 4. 결과 표시
        this.displayResults();
    }

    getScenarioData(scenario) {
        const scenarios = {
            'positive': {
                input: '네, 주문하겠습니다',
                expectedResponse: '주문이 확인되었습니다. 감사합니다.',
                responseType: 'POSITIVE',
                missionCompleted: true
            },
            'negative': {
                input: '아니요, 취소하겠습니다',
                expectedResponse: '주문이 취소되었습니다.',
                responseType: 'NEGATIVE',
                missionCompleted: true
            },
            'unclear': {
                input: '음... 잘 모르겠어요',
                expectedResponse: '죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?',
                responseType: 'UNCLEAR',
                missionCompleted: false
            }
        };
        
        return scenarios[scenario];
    }

    async simulateSTT(scenario) {
        const startTime = Date.now();
        
        // STT 처리 시뮬레이션 (1-2초)
        await this.delay(1500);
        
        const processingTime = Date.now() - startTime;
        const confidence = 0.95 + Math.random() * 0.04; // 95-99%
        
        this.testResults.push({
            step: 'STT (음성 인식)',
            input: scenario.input,
            output: scenario.input,
            success: true,
            processingTime: processingTime,
            confidence: confidence,
            details: `정확도: ${(confidence * 100).toFixed(1)}%, 처리시간: ${processingTime}ms`
        });
    }

    async simulateAI(scenario) {
        const startTime = Date.now();
        
        // AI 처리 시뮬레이션 (2-3초)
        await this.delay(2500);
        
        const processingTime = Date.now() - startTime;
        
        this.testResults.push({
            step: 'AI (응답 생성)',
            input: scenario.input,
            output: scenario.expectedResponse,
            success: true,
            processingTime: processingTime,
            responseType: scenario.responseType,
            missionCompleted: scenario.missionCompleted,
            details: `응답 유형: ${scenario.responseType}, 미션 완료: ${scenario.missionCompleted ? '예' : '아니오'}`
        });
    }

    async simulateTTS(scenario) {
        const startTime = Date.now();
        
        // TTS 처리 시뮬레이션 (1초)
        await this.delay(1000);
        
        const processingTime = Date.now() - startTime;
        
        this.testResults.push({
            step: 'TTS (음성 합성)',
            input: scenario.expectedResponse,
            output: '음성 오디오 생성됨',
            success: true,
            processingTime: processingTime,
            details: `음성 품질: 우수, 처리시간: ${processingTime}ms`
        });
    }

    async playInput() {
        if (!this.selectedScenario) {
            alert('재생할 시나리오를 선택해주세요.');
            return;
        }

        const scenario = this.getScenarioData(this.selectedScenario);
        await this.speakText(scenario.input, '입력 음성');
    }

    async playResponse() {
        if (!this.selectedScenario) {
            alert('재생할 시나리오를 선택해주세요.');
            return;
        }

        const scenario = this.getScenarioData(this.selectedScenario);
        await this.speakText(scenario.expectedResponse, '응답 음성');
    }

    async speakText(text, label) {
        if (!this.synthesizer) {
            alert('이 브라우저는 음성 합성을 지원하지 않습니다.');
            return;
        }

        try {
            // 기존 음성 중지
            this.synthesizer.cancel();
            
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = 'ko-KR';
            utterance.rate = 0.9;
            utterance.pitch = 1.0;
            utterance.volume = 0.8;
            
            console.log(`${label} 재생 중:`, text);
            
            utterance.onstart = () => {
                console.log(`${label} 재생 시작`);
            };
            
            utterance.onend = () => {
                console.log(`${label} 재생 완료`);
            };
            
            utterance.onerror = (event) => {
                console.error(`${label} 재생 오류:`, event.error);
            };
            
            this.synthesizer.speak(utterance);
            
        } catch (error) {
            console.error('음성 재생 오류:', error);
            alert('음성 재생 중 오류가 발생했습니다.');
        }
    }

    stopTest() {
        if (this.synthesizer) {
            this.synthesizer.cancel();
        }
        
        this.isTestRunning = false;
        this.showLoading(false);
        this.updateStatus('ready', '테스트 중지됨');
    }

    displayResults() {
        const resultsContainer = document.getElementById('resultsContainer');
        const testResultsDiv = document.getElementById('testResults');
        
        resultsContainer.innerHTML = '';
        
        this.testResults.forEach((result, index) => {
            const resultDiv = document.createElement('div');
            resultDiv.className = `result-item ${result.success ? 'success' : 'error'}`;
            
            resultDiv.innerHTML = `
                <div class="result-title">
                    <span class="status-indicator ${result.success ? 'ready' : 'error'}"></span>
                    ${result.step}
                </div>
                <div class="result-content">
                    <p><strong>입력:</strong> ${result.input}</p>
                    <p><strong>출력:</strong> ${result.output}</p>
                    <p><strong>처리 시간:</strong> ${result.processingTime}ms</p>
                    <p><strong>상세 정보:</strong> ${result.details}</p>
                    ${result.responseType ? `<p><strong>응답 유형:</strong> ${result.responseType}</p>` : ''}
                    ${result.missionCompleted !== undefined ? `<p><strong>미션 완료:</strong> ${result.missionCompleted ? '예' : '아니오'}</p>` : ''}
                </div>
            `;
            
            resultsContainer.appendChild(resultDiv);
        });
        
        // 전체 결과 요약
        const totalTime = this.testResults.reduce((sum, result) => sum + result.processingTime, 0);
        const successCount = this.testResults.filter(result => result.success).length;
        
        const summaryDiv = document.createElement('div');
        summaryDiv.className = 'result-item success';
        summaryDiv.innerHTML = `
            <div class="result-title">
                <span class="status-indicator ready"></span>
                테스트 요약
            </div>
            <div class="result-content">
                <p><strong>성공한 단계:</strong> ${successCount}/${this.testResults.length}</p>
                <p><strong>총 처리 시간:</strong> ${totalTime}ms</p>
                <p><strong>평균 처리 시간:</strong> ${Math.round(totalTime / this.testResults.length)}ms</p>
                <p><strong>전체 성공률:</strong> ${Math.round((successCount / this.testResults.length) * 100)}%</p>
            </div>
        `;
        
        resultsContainer.appendChild(summaryDiv);
        
        testResultsDiv.style.display = 'block';
    }

    updateStatus(status, message) {
        console.log(`상태 업데이트 [${status}]:`, message);
        
        // 상태 표시 업데이트 (필요시 UI에 상태 표시)
        const statusElement = document.querySelector('.status-indicator');
        if (statusElement) {
            statusElement.className = `status-indicator ${status}`;
        }
    }

    showLoading(show) {
        const loading = document.getElementById('loading');
        loading.style.display = show ? 'block' : 'none';
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// 애플리케이션 초기화
document.addEventListener('DOMContentLoaded', () => {
    console.log('음성 통화 봇 테스트 인터페이스 초기화 중...');
    
    const tester = new VoiceBotTester();
    
    // 전역 접근을 위한 참조 저장
    window.voiceBotTester = tester;
    
    console.log('테스트 인터페이스 준비 완료!');
});

// 키보드 단축키
document.addEventListener('keydown', (event) => {
    if (event.ctrlKey || event.metaKey) {
        switch (event.key) {
            case '1':
                event.preventDefault();
                document.querySelector('[data-scenario="positive"]').click();
                break;
            case '2':
                event.preventDefault();
                document.querySelector('[data-scenario="negative"]').click();
                break;
            case '3':
                event.preventDefault();
                document.querySelector('[data-scenario="unclear"]').click();
                break;
            case ' ':
                event.preventDefault();
                if (window.voiceBotTester) {
                    window.voiceBotTester.startTest();
                }
                break;
        }
    }
});

// 페이지 언로드 시 정리
window.addEventListener('beforeunload', () => {
    if (window.voiceBotTester) {
        window.voiceBotTester.stopTest();
    }
});
