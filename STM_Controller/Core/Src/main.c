/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body with Code Storage
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2025 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <stdio.h>
#include "stm32f4xx.h"
#include "stm32f4xx_hal.h"
#include "lcd_stm32f4.h"
#include <string.h>
#include <stdlib.h>
#include <stdbool.h>
/* USER CODE END Includes */

/* Private variables ---------------------------------------------------------*/
TIM_HandleTypeDef htim2;
TIM_HandleTypeDef htim3;
DMA_HandleTypeDef hdma_tim2_ch1;
UART_HandleTypeDef huart1;

/* USER CODE BEGIN PV */
// Code storage variables
#define MAX_STRINGS 3
char loaded_strings[MAX_STRINGS][50] = {"", "", ""};

volatile uint16_t pot0_value = 0;
volatile uint16_t pot1_value = 0;
volatile uint16_t old_pot0_value = 0;
volatile uint16_t old_pot1_value = 0;

#define RX_BUFFER_SIZE 50
#define RX_SIZE 50
uint8_t rxBuffer[RX_BUFFER_SIZE];
uint8_t rxIndex = 0;
uint8_t rxByte;
volatile uint8_t stringReady = 0;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_DMA_Init(void);
static void UART1_Init(void);
void ADC1_Init(void);
void ADC1_Start(uint8_t channel);
void ADC_IRQHandler(void);
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart);
void handle(char* Msg);


static void send_line(const char *s);
bool waiting_of_connection = true;
bool WFC_Desplay = true;
/* USER CODE BEGIN PFP */
uint32_t lastBlinkMs = 0;
const uint32_t blinkIntervalMs = 1500; // blink interval in ms (adjustable)
uint32_t lastInterruptTime[4] = {0};
#define DEBOUNCE_DELAY 300
/* USER CODE END PFP */
/* LED states */
typedef enum {
    LED_STATE_IDLE = 0,
    LED_STATE_WAITING,        // waiting for PC
    LED_STATE_CONNECTED,      // new connection / connected pulse
    LED_STATE_FOUND_CODE,     // found code (steady pattern)
    LED_STATE_NOT_FOUND,      // code not found/empty (sweep)
    LED_STATE_ERROR           // error (rapid flash)
} LedState;

volatile LedState led_state = LED_STATE_WAITING;

/* timing / animation */
uint32_t led_last_tick = 0;
uint32_t led_phase = 0;
uint32_t led_interval = 200; // default interval ms

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{
  HAL_Init();
  SystemClock_Config();
  MX_GPIO_Init();
  MX_DMA_Init();
  UART1_Init();
  ADC1_Init();
  ADC1_Start(5);
  
  HAL_UART_Receive_IT(&huart1, &rxByte, 1);

  init_LCD();
  lcd_command(CLEAR);
  lcd_putstring("Dongle Lock");
  HAL_Delay(2000);


  char buf[50];

  while (1)
  {
	update_led_patterns();
    if (stringReady)
    {
        stringReady = 0;
        // Trim trailing \r and \n
        while (rxIndex > 0 && (rxBuffer[rxIndex-1] == '\n' || rxBuffer[rxIndex-1] == '\r')) {
            rxBuffer[rxIndex-1] = '\0';
            rxIndex--;
        }
        char *Received = (char*)rxBuffer;
        handle(Received);
        memset(rxBuffer, 0, RX_BUFFER_SIZE);
        rxIndex = 0;
    }
  }
}

void WFC_Desplay_method(void){
	  lcd_command(CLEAR);
	  lcd_putstring("Dongle Lock");
	  lcd_command(LINE_TWO);
	  lcd_putstring("Waiting for PC...");

}

void blink_waiting_leds(void)
{
    uint32_t now = HAL_GetTick();

    if (WFC_Desplay) {
        WFC_Desplay = false;
        WFC_Desplay_method();
    }

    /* check if it's time to toggle */
    if ((now - lastBlinkMs) >= blinkIntervalMs) {
        lastBlinkMs = now;
        /* toggle the LED pins (ports/pins you used before) */
        HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_0);
        HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_1);
        HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_2);
        HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_3);
        HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_4);
        HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_5);
        HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_6);
        HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_7);
    }
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  __HAL_RCC_PWR_CLK_ENABLE();
  __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE3);

  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSI;
  RCC_OscInitStruct.HSIState = RCC_HSI_ON;
  RCC_OscInitStruct.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_NONE;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_HSI;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV1;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_0) != HAL_OK)
  {
    Error_Handler();
  }
}

/**
  * Enable DMA controller clock
  */
static void MX_DMA_Init(void)
{
  __HAL_RCC_DMA1_CLK_ENABLE();
  HAL_NVIC_SetPriority(DMA1_Stream5_IRQn, 0, 0);
  HAL_NVIC_EnableIRQ(DMA1_Stream5_IRQn);
}

/**
  * @brief GPIO Initialization Function
  * @param None
  * @retval None
  */
static void MX_GPIO_Init(void)
{
  GPIO_InitTypeDef GPIO_InitStruct = {0};

  __HAL_RCC_GPIOH_CLK_ENABLE();
  __HAL_RCC_GPIOA_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();
  __HAL_RCC_GPIOC_CLK_ENABLE();

  // LCD pins configuration
  GPIO_InitStruct.Pin = GPIO_PIN_14 | GPIO_PIN_15;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOC, &GPIO_InitStruct);

  GPIO_InitStruct.Pin = GPIO_PIN_8 | GPIO_PIN_9;
  HAL_GPIO_Init(GPIOB, &GPIO_InitStruct);

  GPIO_InitStruct.Pin = GPIO_PIN_12 | GPIO_PIN_15;
  HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);

  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_14 | GPIO_PIN_15, GPIO_PIN_RESET);
  HAL_GPIO_WritePin(GPIOB, GPIO_PIN_8 | GPIO_PIN_9, GPIO_PIN_RESET);
  HAL_GPIO_WritePin(GPIOA, GPIO_PIN_12 | GPIO_PIN_15, GPIO_PIN_RESET);

  // Button configuration (PA0-PA3)
  GPIO_InitStruct.Pin = GPIO_PIN_0 | GPIO_PIN_1 | GPIO_PIN_2 | GPIO_PIN_3;
  GPIO_InitStruct.Mode = GPIO_MODE_IT_FALLING;
  GPIO_InitStruct.Pull = GPIO_PULLUP;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);
    
  HAL_NVIC_SetPriority(EXTI0_IRQn, 2, 0);
  HAL_NVIC_EnableIRQ(EXTI0_IRQn);
  HAL_NVIC_SetPriority(EXTI1_IRQn, 2, 0);
  HAL_NVIC_EnableIRQ(EXTI1_IRQn);
  HAL_NVIC_SetPriority(EXTI2_IRQn, 2, 0);
  HAL_NVIC_EnableIRQ(EXTI2_IRQn);
  HAL_NVIC_SetPriority(EXTI3_IRQn, 2, 0);
  HAL_NVIC_EnableIRQ(EXTI3_IRQn);

  // Potentiometer pins as analog
  GPIOA->MODER |= (3U << (5 * 2)) | (3U << (6 * 2));
  GPIOA->PUPDR &= ~((3U << (5 * 2)) | (3U << (6 * 2)));

  // LED pins
  GPIOB->MODER = 0x5555;
}

void EXTI0_IRQHandler(void)
{
    HAL_GPIO_EXTI_IRQHandler(GPIO_PIN_0);
}

void EXTI1_IRQHandler(void)
{
    HAL_GPIO_EXTI_IRQHandler(GPIO_PIN_1);
}

void EXTI2_IRQHandler(void)
{
    HAL_GPIO_EXTI_IRQHandler(GPIO_PIN_2);
}

void EXTI3_IRQHandler(void)
{
    HAL_GPIO_EXTI_IRQHandler(GPIO_PIN_3);
}

void HAL_GPIO_EXTI_Callback(uint16_t GPIO_Pin)
{

}

void ADC1_Start(uint8_t channel)
{
    ADC1->SQR3 = channel & 0x1F;
    ADC1->CR2 |= ADC_CR2_SWSTART;
}

void UART1_Init(void)
{
    __HAL_RCC_USART1_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    
    GPIO_InitTypeDef GPIO_InitStruct = {0};
    GPIO_InitStruct.Pin = GPIO_PIN_9 | GPIO_PIN_10;
    GPIO_InitStruct.Mode = GPIO_MODE_AF_PP;
    GPIO_InitStruct.Pull = GPIO_NOPULL;
    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_VERY_HIGH;
    GPIO_InitStruct.Alternate = GPIO_AF7_USART1;
    HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);
    
    huart1.Instance = USART1;
    huart1.Init.BaudRate = 115200;
    huart1.Init.WordLength = UART_WORDLENGTH_8B;
    huart1.Init.StopBits = UART_STOPBITS_1;
    huart1.Init.Parity = UART_PARITY_NONE;
    huart1.Init.Mode = UART_MODE_TX_RX;
    huart1.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    huart1.Init.OverSampling = UART_OVERSAMPLING_16;
    HAL_NVIC_EnableIRQ(USART1_IRQn);
    
    if (HAL_UART_Init(&huart1) != HAL_OK)
    {
        Error_Handler();
    }
}

static inline void set_leds_mask(uint8_t mask)
{
    // PB0..PB7 mapped to mask bits 0..7
    for (int i = 0; i < 8; ++i) {
        HAL_GPIO_WritePin(GPIOB, (1 << i), (mask & (1 << i)) ? GPIO_PIN_SET : GPIO_PIN_RESET);
    }
}

void update_led_patterns(void)
{
    uint32_t now = HAL_GetTick();
    uint32_t dt = now - led_last_tick;

    switch (led_state) {
        case LED_STATE_WAITING:
            // Slow alternating: 1500ms in your original code; use nicer alternating every 600ms
            led_interval = 600;
            if (dt >= led_interval) {
                led_last_tick = now;
                led_phase = (led_phase + 1) & 1;
                if (led_phase == 0) {
                    // even: show even LEDs
                    set_leds_mask(0b01010101); // PB0,PB2,PB4,PB6
                } else {
                    // odd: show odd LEDs
                    set_leds_mask(0b10101010); // PB1,PB3,PB5,PB7
                }
            }
            break;

        case LED_STATE_CONNECTED:
            // Quick pulse: two quick flashes then solid for a short time
            // We'll run a short sequence using led_phase
            if (dt >= 150) {
                led_last_tick = now;
                led_phase++;
                if (led_phase == 1) {
                    set_leds_mask(0xFF); // all on
                } else if (led_phase == 2) {
                    set_leds_mask(0x00); // all off
                } else {
                    // after pulses, show a solid 0b00111100 pattern for 2s then revert to FOUND or IDLE
                    set_leds_mask(0b00111100);
                    // keep it visible for 2000 ms
                    if (now - led_last_tick >= 2000) {
                        led_phase = 0;
                        // fall back to a steady connected state (or WAITING->false in your app)
                        led_state = LED_STATE_FOUND_CODE;
                    }
                }
            }
            break;

        case LED_STATE_FOUND_CODE:
            // Found code — steady, pleasant pattern (two center LEDs on)
            set_leds_mask(0b00011100); // e.g., PB2-PB4 on as a "green" steady
            // no animation; keep constant
            break;

        case LED_STATE_NOT_FOUND:
            // Sweep: rotate a single lit LED across PB0..PB7 slowly
            led_interval = 200;
            if (dt >= led_interval) {
                led_last_tick = now;
                led_phase = (led_phase + 1) & 0x07;
                uint8_t mask = (1 << led_phase);
                set_leds_mask(mask);
            }
            break;

        case LED_STATE_ERROR:
            // Fast blink all
            led_interval = 150;
            if (dt >= led_interval) {
                led_last_tick = now;
                led_phase = !led_phase;
                set_leds_mask(led_phase ? 0xFF : 0x00);
            }
            break;

        default:
            set_leds_mask(0x00);
            break;
    }
}


void USART1_IRQHandler(void)
{
    HAL_UART_IRQHandler(&huart1);
}

void ADC_IRQHandler(void)
{
    if (ADC1->SR & ADC_SR_EOC)
    {
        static uint8_t current_channel = 5;
        uint16_t value = ADC1->DR;

        if (current_channel == 5)
        {
            pot0_value = value;
            current_channel = 6;
            ADC1_Start(6);
        }
        else
        {
            pot1_value = value;
            current_channel = 5; 
            ADC1_Start(5);
        }
    }
}

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart)
{
    if (huart->Instance == USART1)
    {
        if (rxByte == '\n' || rxByte == '\r')
        {
            rxBuffer[rxIndex] = '\0';
            stringReady = 1;
        }
        else
        {
            if (rxIndex < RX_SIZE - 1)
                rxBuffer[rxIndex++] = rxByte;
        }

        HAL_UART_Receive_IT(&huart1, &rxByte, 1);
    }
}

void ADC1_Init(void)
{
    RCC->APB2ENR |= RCC_APB2ENR_ADC1EN;

    ADC->CCR &= ~(3U << 16);
    ADC->CCR |= (1U << 16);

    ADC1->CR1 = 0;
    ADC1->CR2 = ADC_CR2_EOCS;
    ADC1->SQR1 = 0;

    ADC1->SMPR2 &= ~((7U << (5 * 3)) | (7U << (6 * 3)));
    ADC1->SMPR2 |=  (7U << (5 * 3)) | (7U << (6 * 3));

    ADC1->CR1 |= ADC_CR1_EOCIE;
    NVIC_EnableIRQ(ADC_IRQn);

    ADC1->CR2 |= ADC_CR2_ADON;
}

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  __disable_irq();
  while (1)
  {
  }
}

// Helper: send a null-terminated string followed by CRLF
static void send_line(const char *s) {
    char buf[128];
    int len = snprintf(buf, sizeof(buf), "%s\r\n", s);
    if (len > 0) {
        HAL_UART_Transmit(&huart1, (uint8_t*)buf, (uint16_t)len, HAL_MAX_DELAY);
    }
}

void handle(char* Msg){
  // Trim leading/trailing whitespace
  while (*Msg == ' ' || *Msg == '\t') Msg++;

  int mlen = strlen(Msg);
  while (mlen > 0 && (Msg[mlen-1] == '\r' || Msg[mlen-1] == '\n' || Msg[mlen-1] == ' ')) {
      Msg[--mlen] = '\0';
  }

  // On CONNECT:
  if (strcmp(Msg, "CONNECT") == 0)
  {
      lcd_command(CLEAR);
      lcd_putstring("Dongle Lock");
      lcd_command(LINE_TWO);
      lcd_putstring("Connected");
      waiting_of_connection = false;
      send_line("CONNECTED");

      // set LED state to quick connected pulse
      led_state = LED_STATE_CONNECTED;
      led_phase = 0;
      led_last_tick = HAL_GetTick();
      return;
  }




  // DISCONNECT command
  if (strcmp(Msg, "DISCONNECT") == 0) {
      lcd_command(CLEAR);
      lcd_putstring("Dongle Lock");
      lcd_command(LINE_TWO);
      lcd_putstring("Disconnected");
      send_line("GoodBye");
      HAL_Delay(5000);
      waiting_of_connection = true;
      WFC_Desplay = true;
      led_state = LED_STATE_WAITING;
      led_phase = 0;
      led_last_tick = HAL_GetTick();
      return;
  }


  // GET_STRINGS - return all stored codes
  if (strcmp(Msg, "GET_STRINGS") == 0) {
      for(int i = 0; i < MAX_STRINGS; i++) {
          send_line(loaded_strings[i]);
      }
      send_line("END_OF_STRINGS");
      return;
  }

  // GET_CODE <n> - return code at position n (1-based) or "EMPTY"
  if (strncmp(Msg, "GET_CODE", 8) == 0) {
      int pos = -1;
      if (sscanf(Msg + 8, " %d", &pos) == 1) {
          if (pos >= 1 && pos <= MAX_STRINGS) {
        	  if (loaded_strings[pos - 1][0] != '\0') {
        	      send_line(loaded_strings[pos - 1]);
        	      // indicate found
        	      led_state = LED_STATE_FOUND_CODE;
        	      led_phase = 0;
        	      led_last_tick = HAL_GetTick();
        	  } else {
        	      send_line("EMPTY__");
        	      // indicate not found
        	      led_state = LED_STATE_NOT_FOUND;
        	      led_phase = 0;
        	      led_last_tick = HAL_GetTick();
        	  }
          } else {
              send_line("EMPTY__");
          }
      } else {
          send_line("EMPTY__");
      }
      return;
  }

  // Code storage: "Code <code_string> <position>"
  if (strncmp(Msg, "Code ", 5) == 0) {
      char code[50] = {0};
      int pos = -1;

      if (sscanf(Msg + 5, "%49s %d", code, &pos) == 2) {
          if (pos >= 1 && pos <= MAX_STRINGS) {
              strncpy(loaded_strings[pos - 1], code, 49);
              loaded_strings[pos - 1][49] = '\0';

              send_line("Saved code!");
              // display on LCD...
              led_state = LED_STATE_FOUND_CODE;
              led_phase = 0;
              led_last_tick = HAL_GetTick();

              // Display on LCD
              lcd_command(CLEAR);
              lcd_putstring("Code Saved");
              lcd_command(LINE_TWO);
              lcd_putstring(code);

          } else {
              send_line("ERROR: Invalid position");
              led_state = LED_STATE_ERROR;
              led_phase = 0;
              led_last_tick = HAL_GetTick();
          }
      } else {
          send_line("ERROR: Invalid format");
          led_state = LED_STATE_ERROR;
          led_phase = 0;
          led_last_tick = HAL_GetTick();
      }
      return;
  }
}







#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
